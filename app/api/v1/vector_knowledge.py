from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.dependencies.auth import get_current_user
from app.document_chunking.schemas import ChunkStrategy
from app.schemas.response import ApiResponse
from app.schemas.user import CurrentUser
from app.vector_knowledge.schemas import VectorSearchRequest
from app.vector_knowledge.service import vector_knowledge_service


router = APIRouter()  # 创建路由对象，供 FastAPI 应用注册

# POST /knowledge/index-file：根据文件路径、租户和分块参数索引文件；需要通过 get_current_user 获取当前用户。
# POST /knowledge/search：根据查询文本和可选元数据条件搜索，top_k 限制返回结果数量。
# DELETE /knowledge/index：清空当前向量索引，并返回清空后的记录数。


class IndexFileRequest(BaseModel):
    """索引文件接口的请求参数及校验规则。"""

    file_path: str = Field(..., min_length=1)  # 必填，文件路径不能为空
    tenant_id: str = Field(default="tenant_001")  # 租户标识，未传时使用默认值
    chunk_strategy: str = Field(default="heading")  # 文档分块策略
    chunk_size: int = Field(default=500, gt=0)  # 分块目标长度，必须大于 0
    chunk_overlap: int = Field(default=80, ge=0)  # 分块重叠长度，不能小于 0


class SearchKnowledgeRequest(BaseModel):
    """知识库搜索接口的请求参数及校验规则。"""

    query: str = Field(..., min_length=1)  # 必填，查询内容不能为空
    top_k: int = Field(default=5, ge=1, le=20)  # 返回数量限制在 1 到 20 之间
    metadata_filter: dict[str, Any] | None = None  # 可选的元数据筛选条件


@router.post(
    "/knowledge/index-file",
    response_model=ApiResponse[dict],
)
async def index_file(
    request: IndexFileRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> ApiResponse[dict]:
    """解析并索引文件，返回分块和向量化统计信息。"""
    result = vector_knowledge_service.index_file(
        file_path=request.file_path,
        tenant_id=request.tenant_id,
        created_by=current_user.user_id,  # 使用当前登录用户作为创建人
        chunk_strategy=ChunkStrategy(request.chunk_strategy),  # 将字符串转换为策略枚举
        chunk_size=request.chunk_size,
        chunk_overlap=request.chunk_overlap,
    )

    # 将索引结果整理为接口响应数据
    return ApiResponse[dict](
        data={
            "total_chunks": result.total_chunks,
            "embedded_chunks": result.embedded_chunks,
            "provider": result.provider.value,
            "vector_store": result.vector_store.value,
            "warnings": result.warnings,
        }
    )


@router.post(
    "/knowledge/search",
    response_model=ApiResponse[dict],
)
async def search_knowledge(
    request: SearchKnowledgeRequest,
) -> ApiResponse[dict]:
    """搜索向量知识库，并返回匹配分块及其相关性分数。"""
    response = vector_knowledge_service.search(
        VectorSearchRequest(
            query=request.query,
            top_k=request.top_k,
            metadata_filter=request.metadata_filter,
        )
    )

    # 把搜索响应中的数据转换为适合 API 返回的字典结构
    return ApiResponse[dict](
        data={
            "query": response.query,
            "top_k": response.top_k,
            "results": [
                {
                    "chunk_id": item.chunk_id,
                    "document_id": item.document_id,
                    "content": item.content,
                    "score": item.score,
                    "metadata": item.metadata,
                }
                for item in response.results
            ],
        }
    )


@router.delete(
    "/knowledge/index",
    response_model=ApiResponse[dict],
)
async def clear_index() -> ApiResponse[dict]:
    """清空向量索引，并返回确认信息和清空后的记录数。"""
    vector_knowledge_service.clear_index()

    return ApiResponse[dict](
        data={
            "message": "向量索引已清空",
            "count": vector_knowledge_service.count(),
        }
    )