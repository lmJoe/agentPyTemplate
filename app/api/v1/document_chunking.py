from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.dependencies.auth import get_current_user
from app.document_chunking.schemas import ChunkConfig, ChunkStrategy
from app.document_chunking.service import document_chunking_service
from app.document_parsing.service import document_parsing_service
from app.schemas.response import ApiResponse
from app.schemas.user import CurrentUser


# 创建 FastAPI 路由器，用于注册文档切分接口。
router = APIRouter()


# **整体作用：**这段代码定义了 POST /documents/chunk 接口。
# 客户端提交文件路径、切分策略和切分参数后，接口会先调用文档解析服务读取文件，再调用切分服务生成文本块，最后将文档信息、切片数量、提示信息和切片内容包装在 ApiResponse 中返回。

class ChunkFileRequest(BaseModel):
    """文档切分接口的请求参数。"""

    file_path: str = Field(..., min_length=1)  # 待解析文件的路径
    tenant_id: str = Field(default="tenant_001")  # 租户标识

    # 限定可选切分策略，默认按段落切分。
    strategy: Literal[
        "fixed_size",
        "paragraph",
        "page",
        "element",
        "heading",
        "table_aware",
        "code_aware",
    ] = "paragraph"

    chunk_size: int = Field(default=500, gt=0)  # 切片目标长度，必须大于 0
    chunk_overlap: int = Field(default=80, ge=0)  # 切片重叠长度，不能小于 0
    min_chunk_size: int = Field(default=30, ge=0)  # 最小切片长度，不能小于 0


@router.post(
    "/documents/chunk",
    response_model=ApiResponse[dict],
)
async def chunk_document(
    request: ChunkFileRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> ApiResponse[dict]:
    """解析指定文件，按请求配置切分，并返回切片结果。"""

    # 先解析源文件，并记录租户和当前用户信息。
    parsed_document = document_parsing_service.parse_file(
        file_path=request.file_path,
        tenant_id=request.tenant_id,
        created_by=current_user.user_id,
    )

    # 将请求中的参数转换为切分配置对象。
    config = ChunkConfig(
        strategy=ChunkStrategy(request.strategy),
        chunk_size=request.chunk_size,
        chunk_overlap=request.chunk_overlap,
        min_chunk_size=request.min_chunk_size,
    )

    # 调用切分服务，按配置生成文本块。
    result = document_chunking_service.split_document(
        document=parsed_document,
        config=config,
    )

    # 将切分结果整理成 API 响应数据。
    return ApiResponse[dict](
        data={
            "document_id": result.document_id,
            "title": result.title,
            "strategy": result.strategy.value,
            "total_chunks": result.total_chunks,
            "warnings": result.warnings,
            "chunks": [
                {
                    "chunk_id": chunk.chunk_id,
                    "document_id": chunk.document_id,
                    "chunk_index": chunk.chunk_index,
                    "content": chunk.content,
                    "strategy": chunk.strategy.value,
                    "metadata": chunk.metadata,
                }
                for chunk in result.chunks
            ],
        }
    )