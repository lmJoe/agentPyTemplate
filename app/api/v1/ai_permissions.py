from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.ai_permissions.service import ai_permission_service
from app.schemas.response import ApiResponse

# 代码使用 FastAPI 将前面的权限服务封装成 HTTP 接口，提供智能体、普通工具、MCP 工具和 MCP 资源的权限检查，以及审批和审计查询接口。



# 创建路由器；还需要将它注册到 FastAPI 应用中才能提供接口。
router = APIRouter()


class AgentAccessApiRequest(BaseModel):
    """智能体权限检查请求。"""

    role: str = Field(default="customer_service")  # 演示角色，默认为客服
    agent_id: str = Field(..., min_length=1)       # 必填，且不能为空字符串


class ToolCheckApiRequest(BaseModel):
    """普通工具权限检查请求。"""

    role: str = Field(default="customer_service")
    tool_name: str = Field(..., min_length=1)  # 工具名称
    arguments: dict = Field(default_factory=dict)  # 工具参数，默认为新字典


class MCPToolCheckApiRequest(BaseModel):
    """MCP 工具权限检查请求。"""

    role: str = Field(default="customer_service")
    server_name: str = Field(..., min_length=1)  # MCP 服务名
    tool_name: str = Field(..., min_length=1)    # MCP 工具名
    arguments: dict = Field(default_factory=dict)


class MCPResourceCheckApiRequest(BaseModel):
    """MCP 资源读取权限检查请求。"""

    role: str = Field(default="customer_service")
    server_name: str = Field(..., min_length=1)   # MCP 服务名
    resource_uri: str = Field(..., min_length=1)  # MCP 资源 URI


@router.post(
    "/ai-permissions/agent/check",
    response_model=ApiResponse[dict],
)
async def check_agent(
    request: AgentAccessApiRequest,
) -> ApiResponse[dict]:
    """检查指定演示角色是否可以使用智能体。"""

    # 根据请求中的角色创建演示用户上下文。
    context = ai_permission_service.demo_context(request.role)

    # 调用权限服务，并将结果放入统一响应的 data 字段。
    return ApiResponse[dict](
        data=ai_permission_service.check_agent_access(
            context=context,
            agent_id=request.agent_id,
        )
    )


@router.post(
    "/ai-permissions/tool/check",
    response_model=ApiResponse[dict],
)
async def check_tool(
    request: ToolCheckApiRequest,
) -> ApiResponse[dict]:
    """检查指定演示角色是否可以调用普通工具。"""

    context = ai_permission_service.demo_context(request.role)

    return ApiResponse[dict](
        data=ai_permission_service.check_tool_call(
            context=context,
            tool_name=request.tool_name,
            arguments=request.arguments,
        )
    )


@router.post(
    "/ai-permissions/mcp-tool/check",
    response_model=ApiResponse[dict],
)
async def check_mcp_tool(
    request: MCPToolCheckApiRequest,
) -> ApiResponse[dict]:
    """检查指定演示角色是否可以调用 MCP 工具。"""

    context = ai_permission_service.demo_context(request.role)

    return ApiResponse[dict](
        data=ai_permission_service.check_mcp_tool_call(
            context=context,
            server_name=request.server_name,
            tool_name=request.tool_name,
            arguments=request.arguments,
        )
    )


@router.post(
    "/ai-permissions/mcp-resource/check",
    response_model=ApiResponse[dict],
)
async def check_mcp_resource(
    request: MCPResourceCheckApiRequest,
) -> ApiResponse[dict]:
    """检查指定演示角色是否可以读取 MCP 资源。"""

    context = ai_permission_service.demo_context(request.role)

    return ApiResponse[dict](
        data=ai_permission_service.check_mcp_resource_read(
            context=context,
            server_name=request.server_name,
            resource_uri=request.resource_uri,
        )
    )


@router.post(
    "/ai-permissions/approvals/{approval_id}/approve",
    response_model=ApiResponse[dict],
)
async def approve(
    approval_id: str,                  # 路径中的审批 ID
    approved_by: str = "manager_001",  # 查询参数，默认为 manager_001
) -> ApiResponse[dict]:
    """将指定审批请求标记为通过。"""

    return ApiResponse[dict](
        data=ai_permission_service.approve(
            approval_id=approval_id,
            approved_by=approved_by,
        )
    )


@router.get(
    "/ai-permissions/approvals",
    response_model=ApiResponse[list[dict]],
)
async def list_approvals() -> ApiResponse[list[dict]]:
    """返回当前审批服务中的所有审批请求。"""

    return ApiResponse[list[dict]](
        data=ai_permission_service.list_approvals()
    )


@router.get(
    "/ai-permissions/audit-events",
    response_model=ApiResponse[list[dict]],
)
async def audit_events() -> ApiResponse[list[dict]]:
    """返回当前审计记录器中的所有事件。"""

    return ApiResponse[list[dict]](
        data=ai_permission_service.list_audit_events()
    )