from dataclasses import asdict
from typing import Any, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.dependencies.auth import get_current_user
from app.document_chunking.schemas import ChunkStrategy
from app.enterprise_kb.schemas import (
    FeedbackRating,
    KnowledgeChatRequest,
)
from app.enterprise_kb.service import enterprise_kb_service
from app.schemas.response import ApiResponse
from app.schemas.user import CurrentUser

# POST /enterprise-kb/documents/index-file	导入、解析、切分并索引文件
# GET /enterprise-kb/documents	查询知识库文档
# POST /enterprise-kb/chat	发起知识库问答
# GET /enterprise-kb/query-logs	查询历史问答记录
# POST /enterprise-kb/feedback	提交回答评价
# GET /enterprise-kb/feedbacks	查询用户反馈
# GET /enterprise-kb/stats	获取文档、问答和反馈统计
# POST /enterprise-kb/evaluation	运行 RAG 效果评测



# 创建路由对象；通常会在主应用中通过 include_router() 注册
router = APIRouter()


class IndexFileApiRequest(BaseModel):
    """文件入库接口的请求参数。"""

    # 待索引文件路径，不能为空
    file_path: str = Field(..., min_length=1)

    # 所属租户 ID
    tenant_id: str = Field(default="tenant_001")

    # 可选的文档分类和所属部门
    doc_type: str | None = None
    department: str | None = None

    # 文档版本号
    version: str = "v1"

    # 限定允许使用的文本切分策略
    chunk_strategy: Literal[
        "fixed_size",
        "paragraph",
        "page",
        "element",
        "heading",
        "table_aware",
        "code_aware",
    ] = "heading"

    # 每个文本块的最大长度，必须大于 0
    chunk_size: int = Field(default=500, gt=0)

    # 相邻文本块的重叠长度，不能小于 0
    chunk_overlap: int = Field(default=80, ge=0)


class ChatApiRequest(BaseModel):
    """知识库问答接口的请求参数。"""

    # 用户问题，不能为空
    question: str = Field(..., min_length=1)

    # 当前租户
    tenant_id: str = Field(default="tenant_001")

    # 最多召回多少个相关文本块，范围为 1～20
    top_k: int = Field(default=3, ge=1, le=20)

    # 可选的元数据筛选条件，例如部门、文档类型、版本等
    metadata_filter: dict[str, Any] | None = None


class FeedbackApiRequest(BaseModel):
    """问答反馈接口的请求参数。"""

    # 要评价的问答记录 ID
    query_id: str = Field(..., min_length=1)

    # 当前租户
    tenant_id: str = Field(default="tenant_001")

    # 限制评价只能是 good、bad 或 unknown
    rating: Literal["good", "bad", "unknown"] = "unknown"

    # 用户补充评价
    comment: str = ""


@router.post(
    "/enterprise-kb/documents/index-file",
    response_model=ApiResponse[dict],
)
async def index_file(
    request: IndexFileApiRequest,
    # 从认证依赖中获取当前登录用户
    current_user: CurrentUser = Depends(get_current_user),
) -> ApiResponse[dict]:
    """解析、切分并索引一个本地文件。"""

    result = enterprise_kb_service.index_file(
        file_path=request.file_path,
        tenant_id=request.tenant_id,
        created_by=current_user.user_id,
        doc_type=request.doc_type,
        department=request.department,
        version=request.version,

        # 将接口传入的字符串转换为 ChunkStrategy 枚举
        chunk_strategy=ChunkStrategy(request.chunk_strategy),
        chunk_size=request.chunk_size,
        chunk_overlap=request.chunk_overlap,
    )

    # 使用统一 ApiResponse 包装响应数据
    return ApiResponse[dict](
        data={
            "message": result.message,
            "chunk_count": result.chunk_count,
            "document": asdict(result.document),
        }
    )


@router.get(
    "/enterprise-kb/documents",
    response_model=ApiResponse[list[dict]],
)
async def list_documents(
    tenant_id: str = "tenant_001",
) -> ApiResponse[list[dict]]:
    """查询指定租户的全部知识库文档。"""

    documents = enterprise_kb_service.list_documents(
        tenant_id=tenant_id
    )

    return ApiResponse[list[dict]](
        data=[
            asdict(document)
            for document in documents
        ]
    )


@router.post(
    "/enterprise-kb/chat",
    response_model=ApiResponse[dict],
)
async def chat(
    request: ChatApiRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> ApiResponse[dict]:
    """执行一次 RAG 知识库问答。"""

    response = enterprise_kb_service.chat(
        KnowledgeChatRequest(
            question=request.question,
            tenant_id=request.tenant_id,
            user_id=current_user.user_id,
            top_k=request.top_k,
            metadata_filter=request.metadata_filter,
        )
    )

    return ApiResponse[dict](
        data={
            "query_id": response.query_id,
            "question": response.question,
            "answer": response.answer,

            # 将引用来源转换为可 JSON 序列化的字典
            "sources": [
                asdict(source)
                for source in response.sources
            ],
            "fallback_reason": response.fallback_reason,
            "debug": response.debug,
        }
    )


@router.get(
    "/enterprise-kb/query-logs",
    response_model=ApiResponse[list[dict]],
)
async def list_query_logs(
    tenant_id: str = "tenant_001",
    limit: int = 20,
) -> ApiResponse[list[dict]]:
    """查询指定租户最近的问答日志。"""

    logs = enterprise_kb_service.list_query_logs(
        tenant_id=tenant_id,
        limit=limit,
    )

    return ApiResponse[list[dict]](
        data=[
            asdict(log)
            for log in logs
        ]
    )


@router.post(
    "/enterprise-kb/feedback",
    response_model=ApiResponse[dict],
)
async def submit_feedback(
    request: FeedbackApiRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> ApiResponse[dict]:
    """为指定问答记录提交用户反馈。"""

    feedback = enterprise_kb_service.submit_feedback(
        query_id=request.query_id,
        tenant_id=request.tenant_id,
        user_id=current_user.user_id,

        # 将字符串评价转换为 FeedbackRating 枚举
        rating=FeedbackRating(request.rating),
        comment=request.comment,
    )

    return ApiResponse[dict](
        data=asdict(feedback)
    )


@router.get(
    "/enterprise-kb/feedbacks",
    response_model=ApiResponse[list[dict]],
)
async def list_feedbacks(
    tenant_id: str = "tenant_001",
    limit: int = 20,
) -> ApiResponse[list[dict]]:
    """查询指定租户最近的用户反馈。"""

    feedbacks = enterprise_kb_service.list_feedbacks(
        tenant_id=tenant_id,
        limit=limit,
    )

    return ApiResponse[list[dict]](
        data=[
            asdict(feedback)
            for feedback in feedbacks
        ]
    )


@router.get(
    "/enterprise-kb/stats",
    response_model=ApiResponse[dict],
)
async def get_stats(
    tenant_id: str = "tenant_001",
) -> ApiResponse[dict]:
    """获取指定租户的知识库统计信息。"""

    stats = enterprise_kb_service.get_stats(
        tenant_id=tenant_id
    )

    return ApiResponse[dict](
        data=asdict(stats)
    )


@router.post(
    "/enterprise-kb/evaluation",
    response_model=ApiResponse[dict],
)
async def run_evaluation() -> ApiResponse[dict]:
    """运行完整 RAG 评测并返回报告。"""

    report = enterprise_kb_service.run_evaluation()

    return ApiResponse[dict](
        data=report
    )