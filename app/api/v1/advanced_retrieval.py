from typing import Any, Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.advanced_retrieval.schemas import (
    AdvancedRetrievalRequest,
    RetrievalConfig,
    RetrievalMode,
)
from app.advanced_retrieval.service import advanced_retrieval_service
from app.schemas.response import ApiResponse


# 创建 FastAPI 路由对象。
router = APIRouter()


# 该接口对外暴露了一个 POST /knowledge/advanced-search API，用于调用前面实现的高级知识库检索流程
# HTTP 请求
#   ↓
# AdvancedRetrievalApiRequest 参数校验
#   ↓
# 转换为 RetrievalConfig
#   ↓
# AdvancedRetrievalService.retrieve()
#   ↓
# 查询改写 → 多查询 → 混合检索 → 去重 → MMR → 重排序
#   ↓
# 构建 context、sources 和 results
#   ↓
# ApiResponse JSON 响应


class AdvancedRetrievalApiRequest(BaseModel):
    """
    高级检索接口的请求参数模型。

    Pydantic 会根据字段类型和 Field 中的约束，
    自动校验客户端传入的请求数据。
    """

    # 用户查询内容，不能为空。
    query: str = Field(..., min_length=1)

    # 检索模式：仅向量、仅关键词或混合检索。
    mode: Literal["vector", "keyword", "hybrid"] = "hybrid"

    # 最终返回的结果数量，范围为 1 到 20。
    top_k: int = Field(default=5, ge=1, le=20)

    # 初步召回的候选数量，范围为 1 到 100。
    candidate_k: int = Field(default=20, ge=1, le=100)

    # 向量检索分数权重，范围为 0 到 1。
    vector_weight: float = Field(default=0.7, ge=0, le=1)

    # 关键词检索分数权重，范围为 0 到 1。
    keyword_weight: float = Field(default=0.3, ge=0, le=1)

    # 是否启用问题改写。
    use_query_rewrite: bool = True

    # 是否启用多查询扩展。
    use_multi_query: bool = True

    # 是否启用 MMR 多样性筛选。
    use_mmr: bool = True

    # 是否启用规则重排序。
    use_rerank: bool = True

    # 最低可接受结果分数，小于该分数时触发兜底。
    min_score: float = Field(default=0.05, ge=0)

    # 最终传给大模型的上下文最大字符数。
    max_context_chars: int = Field(default=2000, ge=100)

    # 可选的元数据过滤条件。
    # 例如：{"doc_type": "invoice"}、
    #       {"department": ["hr", "finance"]}
    metadata_filter: dict[str, Any] | None = None


@router.post(
    "/knowledge/advanced-search",

    # 声明接口响应的数据结构。
    response_model=ApiResponse[dict],
)
async def advanced_search(
    request: AdvancedRetrievalApiRequest,
) -> ApiResponse[dict]:
    """
    高级知识库检索接口。

    接收 API 请求参数，将其转换为内部检索配置，
    执行完整检索流程，并返回结果、上下文、来源和调试信息。
    """

    # 将 API 层请求模型转换为领域层的 RetrievalConfig。
    # RetrievalMode(request.mode) 会把字符串转换为枚举值。
    config = RetrievalConfig(
        mode=RetrievalMode(request.mode),
        top_k=request.top_k,
        candidate_k=request.candidate_k,
        vector_weight=request.vector_weight,
        keyword_weight=request.keyword_weight,
        use_query_rewrite=request.use_query_rewrite,
        use_multi_query=request.use_multi_query,
        use_mmr=request.use_mmr,
        use_rerank=request.use_rerank,
        min_score=request.min_score,
        max_context_chars=request.max_context_chars,
        metadata_filter=request.metadata_filter,
    )

    # 调用高级检索服务，执行改写、混合检索、去重、
    # MMR、重排序和上下文构建等完整流程。
    response = advanced_retrieval_service.retrieve(
        AdvancedRetrievalRequest(
            query=request.query,
            config=config,
        )
    )

    # 将内部响应对象转换为 API 对外返回的字典结构。
    return ApiResponse[dict](
        data={
            # 用户的原始问题。
            "original_query": response.original_query,

            # 经意图识别或规则扩展后的检索问题。
            "rewritten_query": response.rewritten_query,

            # 实际执行检索的一个或多个查询语句。
            "queries": response.queries,

            # 无结果或结果分数过低时的兜底原因。
            "fallback_reason": response.fallback_reason,

            # 可直接用于大模型 Prompt 的格式化上下文。
            "context": response.context,

            # 文档来源、页码、标题等引用信息。
            "sources": response.sources,

            # 检索过程的辅助调试信息。
            "debug": response.debug,

            # 将检索结果对象转换为可 JSON 序列化的字典列表。
            "results": [
                {
                    "chunk_id": item.chunk_id,
                    "document_id": item.document_id,
                    "content": item.content,

                    # 向量检索得分。
                    "vector_score": item.vector_score,

                    # 关键词检索得分。
                    "keyword_score": item.keyword_score,

                    # 混合检索、重排后的最终分数。
                    "final_score": item.final_score,

                    # 命中方式，例如 ["vector", "keyword"]。
                    "matched_by": item.matched_by,

                    # 文档类型、文件路径、标题、页码等附加信息。
                    "metadata": item.metadata,
                }
                for item in response.results
            ],
        }
    )