from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.dependencies.auth import get_current_user
from app.langgraph_memory.service import langgraph_memory_service
from app.schemas.response import ApiResponse
from app.schemas.user import CurrentUser


# 创建路由器，供 FastAPI 主应用注册。
router = APIRouter()


class MemoryChatRequest(BaseModel):
    """记忆对话接口的请求体。"""

    # 用户问题不能为空。
    question: str = Field(..., min_length=1)

    # 会话 ID 用于区分同一用户的不同对话。
    conversation_id: str = Field(..., min_length=1)

    # 租户 ID；未传入时使用默认租户。
    tenant_id: str = Field(default="tenant_001")


@router.post(
    "/langgraph/memory/chat",
    response_model=ApiResponse[dict],
)
async def memory_chat(
    request: MemoryChatRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> ApiResponse[dict]:
    """处理一轮记忆对话请求。"""

    # 从认证信息中取得当前用户 ID，
    # 并将请求参数交给 LangGraph 记忆服务。
    result = langgraph_memory_service.chat(
        tenant_id=request.tenant_id,
        user_id=current_user.user_id,
        conversation_id=request.conversation_id,
        question=request.question,
    )

    # 按统一 API 响应格式返回服务结果。
    return ApiResponse[dict](
        data=result
    )


@router.get(
    "/langgraph/memory/list",
    response_model=ApiResponse[list[dict]],
)
async def list_memory(
    tenant_id: str = "tenant_001",
    memory_type: str = "preferences",
    current_user: CurrentUser = Depends(get_current_user),
) -> ApiResponse[list[dict]]:
    """查询当前登录用户指定类别的长期记忆。"""

    # tenant_id 和 memory_type 可由调用方指定；
    # user_id 从当前登录用户信息中取得。
    result = langgraph_memory_service.list_memories(
        tenant_id=tenant_id,
        user_id=current_user.user_id,
        memory_type=memory_type,
    )

    # 将记忆列表包装成统一 API 响应格式。
    return ApiResponse[list[dict]](
        data=result
    )