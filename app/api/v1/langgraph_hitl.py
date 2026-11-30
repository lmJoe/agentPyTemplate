# Literal 用于把请求字段限制为指定的字符串选项。
from typing import Literal

# APIRouter 用于定义一组 API 路由；Depends 用于声明依赖注入。
from fastapi import APIRouter, Depends

# BaseModel 定义请求体结构；Field 设置字段校验规则和默认值。
from pydantic import BaseModel, Field

# 获取当前登录用户的依赖函数。
from app.dependencies.auth import get_current_user

# 封装好的 LangGraph 人工审核服务实例。
from app.langgraph_hitl.service import langgraph_hitl_service

# 统一 API 响应结构和当前用户类型。
from app.schemas.response import ApiResponse
from app.schemas.user import CurrentUser


# 创建路由器，之后需要在 FastAPI 主应用中注册它。
router = APIRouter()


class HITLStartRequest(BaseModel):
    """启动退款人工审核流程时的请求体。"""

    question: str = Field(..., min_length=1)  # 用户的问题，不能为空
    conversation_id: str = Field(..., min_length=1)  # 会话 ID，不能为空
    tenant_id: str = Field(default="tenant_001")  # 租户 ID，未传时使用默认值


class HITLDecisionRequest(BaseModel):
    """恢复人工审核流程时的请求体。"""

    conversation_id: str = Field(..., min_length=1)  # 要恢复的会话 ID
    tenant_id: str = Field(default="tenant_001")  # 租户 ID

    # 人工审核决定，只允许批准、拒绝或修改。
    type: Literal["approve", "reject", "edit"]

    reason: str | None = None  # 审核原因，可选
    edited_payload: dict | None = None  # edit 决定时提交的修改数据


@router.post(
    "/langgraph/hitl/refund/start",
    response_model=ApiResponse[dict],  # 将响应声明为统一格式，data 中包含字典
)
async def start_hitl_refund(
    request: HITLStartRequest,
    # FastAPI 会调用 get_current_user 获取登录用户，并注入到参数中。
    current_user: CurrentUser = Depends(get_current_user),
) -> ApiResponse[dict]:
    """启动退款处理流程。"""

    # 把用户问题、租户、当前用户和会话 ID 交给服务层。
    result = langgraph_hitl_service.start(
        user_question=request.question,
        tenant_id=request.tenant_id,
        user_id=current_user.user_id,
        conversation_id=request.conversation_id,
    )

    # 将服务层结果包装为统一的 API 响应。
    return ApiResponse[dict](
        data=result
    )


@router.get(
    "/langgraph/hitl/refund/state/{conversation_id}",
    response_model=ApiResponse[dict],
)
async def get_hitl_state(
    conversation_id: str,  # 从 URL 路径中读取会话 ID
    tenant_id: str = "tenant_001",  # 从查询参数读取；未提供时使用默认租户
    current_user: CurrentUser = Depends(get_current_user),
) -> ApiResponse[dict]:
    """查询当前用户在指定会话中的图状态。"""

    # 使用当前用户和会话信息定位对应的 LangGraph 状态。
    result = langgraph_hitl_service.get_state(
        tenant_id=tenant_id,
        user_id=current_user.user_id,
        conversation_id=conversation_id,
    )

    return ApiResponse[dict](
        data=result
    )


@router.post(
    "/langgraph/hitl/refund/resume",
    response_model=ApiResponse[dict],
)
async def resume_hitl_refund(
    request: HITLDecisionRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> ApiResponse[dict]:
    """提交人工决定，恢复暂停的退款流程。"""

    # reviewer_id 取自已认证的当前用户，不由请求体任意指定。
    decision = {
        "type": request.type,
        "reviewer_id": current_user.user_id,
        "reason": request.reason,
    }

    # 只有 edit 决定需要附带人工修改后的退款数据。
    if request.type == "edit":
        decision["edited_payload"] = request.edited_payload

    # 将审核决定提交给服务层，恢复对应会话中的图流程。
    result = langgraph_hitl_service.resume(
        tenant_id=request.tenant_id,
        user_id=current_user.user_id,
        conversation_id=request.conversation_id,
        decision=decision,
    )

    return ApiResponse[dict](
        data=result
    )