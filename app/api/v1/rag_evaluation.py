# Literal 用于限制字段只能取指定字符串值
from typing import Literal

# FastAPI 路由工具
from fastapi import APIRouter

# Pydantic 用于请求参数校验和数据模型定义
from pydantic import BaseModel, Field

# 检索模式枚举
from app.advanced_retrieval.schemas import RetrievalMode

# RAG 评测服务单例
from app.rag_evaluation.service import rag_evaluation_service

# 项目统一 API 响应结构
from app.schemas.response import ApiResponse


# 创建路由对象，通常会在主应用中注册到 FastAPI
router = APIRouter()


# GET /rag-evaluation/cases：获取黄金测试集。
# POST /rag-evaluation/retrieval：评估检索效果。
# POST /rag-evaluation/generation：评估回答生成效果。
# POST /rag-evaluation/full-report：生成默认完整评测报告。
# POST /rag-evaluation/compare-strategies：比较多个检索策略。


class EvaluationRequest(BaseModel):
    """
    RAG 评测接口的请求参数模型。

    FastAPI 会自动：
    - 校验请求体；
    - 生成 Swagger/OpenAPI 文档；
    - 参数不合法时返回 422 错误。
    """

    # 只允许三种检索模式
    mode: Literal["vector", "keyword", "hybrid"] = "hybrid"

    # Top-K 检索数量，限制在 1～20 之间
    top_k: int = Field(default=3, ge=1, le=20)

    # 是否启用查询改写
    use_query_rewrite: bool = True

    # 是否将原问题扩展为多个查询
    use_multi_query: bool = True

    # 是否使用 MMR 提升检索结果多样性
    use_mmr: bool = True

    # 是否对候选结果执行重排序
    use_rerank: bool = True


@router.get(
    "/rag-evaluation/cases",
    response_model=ApiResponse[list[dict]],
)
async def list_evaluation_cases() -> ApiResponse[list[dict]]:
    """
    获取全部黄金评测用例。

    返回每条用例的问题、期望知识块、标准答案、
    关键词、来源路径和元数据过滤条件等信息。
    """
    return ApiResponse[list[dict]](
        data=rag_evaluation_service.list_cases()
    )


@router.post(
    "/rag-evaluation/retrieval",
    response_model=ApiResponse[dict],
)
async def evaluate_retrieval(
    request: EvaluationRequest,
) -> ApiResponse[dict]:
    """
    批量执行检索质量评测。

    主要返回：
    - Hit Rate
    - Recall@K
    - Precision@K
    - MRR
    - NDCG@K
    - 来源准确性
    """

    # 将请求中的字符串模式转换为 RetrievalMode 枚举
    result = rag_evaluation_service.evaluate_retrieval(
        mode=RetrievalMode(request.mode),
        top_k=request.top_k,
        use_query_rewrite=request.use_query_rewrite,
        use_multi_query=request.use_multi_query,
        use_mmr=request.use_mmr,
        use_rerank=request.use_rerank,
    )

    # 使用项目统一的 API 响应格式返回结果
    return ApiResponse[dict](
        data=result
    )


@router.post(
    "/rag-evaluation/generation",
    response_model=ApiResponse[dict],
)
async def evaluate_generation(
    request: EvaluationRequest,
) -> ApiResponse[dict]:
    """
    批量执行生成回答质量评测。

    除了检索外，还会生成回答并计算：
    - 忠实度（faithfulness）
    - 回答相关性
    - 回答正确性
    - 上下文相关性
    - 引用准确性
    - 缺失关键词和无依据表述
    """
    result = rag_evaluation_service.evaluate_generation(
        mode=RetrievalMode(request.mode),
        top_k=request.top_k,
        use_query_rewrite=request.use_query_rewrite,
        use_multi_query=request.use_multi_query,
        use_mmr=request.use_mmr,
        use_rerank=request.use_rerank,
    )

    return ApiResponse[dict](
        data=result
    )


@router.post(
    "/rag-evaluation/full-report",
    response_model=ApiResponse[dict],
)
async def run_full_report() -> ApiResponse[dict]:
    """
    使用默认完整混合检索配置生成完整评测报告。

    默认启用查询改写、多查询、MMR 和重排序。
    """
    result = rag_evaluation_service.run_full_report()

    return ApiResponse[dict](
        data=result
    )


@router.post(
    "/rag-evaluation/compare-strategies",
    response_model=ApiResponse[list[dict]],
)
async def compare_strategies() -> ApiResponse[list[dict]]:
    """
    比较预设的多种检索策略。

    例如：
    - 纯向量检索；
    - 基础混合检索；
    - 混合检索 + 查询改写 + 多查询；
    - 启用 MMR 与重排序的完整策略。
    """
    result = rag_evaluation_service.compare_strategies()

    return ApiResponse[list[dict]](
        data=result
    )