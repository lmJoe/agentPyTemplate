from dataclasses import asdict

# 导入模块级审批服务和审计记录器实例。
from app.ai_permissions.approval import approval_service
from app.ai_permissions.audit import audit_logger

# 导入各类权限检查组件。
from app.ai_permissions.mcp_guard import MCPPermissionGuard
from app.ai_permissions.permission_engine import PermissionEngine
from app.ai_permissions.rag_guard import RAGPermissionGuard
from app.ai_permissions.tool_guard import ToolPermissionGuard

from app.ai_permissions.schemas import (
    PermissionCheckRequest,  # 通用权限检查请求
    ResourceRef,             # 资源引用
    ResourceType,            # 资源类型
    RiskLevel,               # 风险等级
    UserContext,             # 用户上下文
)

# 是前面各个组件的统一服务入口。它将通用权限引擎、RAG 权限过滤、工具和 MCP 权限检查、审批服务以及审计记录器组合起来，供其他模块调用。
# 例如，调用 check_tool_call 检查退款工具时，服务先调用 ToolPermissionGuard，随后记录审计事件。如果结果要求审批，就创建审批请求并将其放入返回值。
class AIPermissionService:
    """统一封装 AI 相关的权限检查、审批和审计操作。"""

    def __init__(self):
        # 通用资源权限检查引擎。
        self.engine = PermissionEngine()

        # RAG 检索结果过滤器。
        self.rag_guard = RAGPermissionGuard()

        # 普通工具和 MCP 工具、资源的权限检查器。
        self.tool_guard = ToolPermissionGuard()
        self.mcp_guard = MCPPermissionGuard()

    def demo_context(
        self,
        role: str = "customer_service",
    ) -> UserContext:
        """按角色生成演示用用户上下文。"""

        # 管理员演示账户。
        if role == "admin":
            return UserContext(
                tenant_id="tenant_001",
                user_id="admin_001",
                roles=["admin"],
                departments=["service", "finance", "hr"],
                permissions=[
                    "agent:*:use",  # 对所有智能体拥有 use 通配权限
                    "tool.query_order.call",
                    "tool.refund_order.call",
                    "tool.send_email.call",
                    "mcp.order.query_order_status.call",
                    "mcp.order.refund_order.call",
                    "mcp.kb.policy_refund.read",
                ],
                max_sensitivity_level=5,
            )

        # 财务人员演示账户。
        if role == "finance":
            return UserContext(
                tenant_id="tenant_001",
                user_id="finance_001",
                roles=["finance"],
                departments=["finance"],
                permissions=[
                    "agent:finance_agent:use",
                    "knowledge_base:kb_finance:read",
                ],
                max_sensitivity_level=4,
            )

        # 默认返回客服演示账户。
        return UserContext(
            tenant_id="tenant_001",
            user_id="cs_001",
            roles=["customer_service"],
            departments=["service"],
            permissions=[
                "agent:customer_service_agent:use",
                "knowledge_base:kb_customer_service:read",
                "tool.query_order.call",
                "mcp.order.query_order_status.call",
                "mcp.kb.policy_refund.read",
            ],
            max_sensitivity_level=2,
        )

    def check_agent_access(
        self,
        context: UserContext,
        agent_id: str,
    ) -> dict:
        """检查当前用户是否可以使用指定智能体。"""

        # 根据传入的智能体 ID 构造资源引用。
        resource = ResourceRef(
            resource_type=ResourceType.AGENT,
            resource_id=agent_id,
            tenant_id=context.tenant_id,
        )

        # 使用通用权限引擎检查 use 操作。
        result = self.engine.check(
            PermissionCheckRequest(
                context=context,
                resource=resource,
                action="use",
            )
        )

        # 记录检查结果。
        audit_logger.record(
            context=context,
            resource=resource,
            action="use",
            decision=result.decision,
            reason=result.reason,
        )

        # 将数据类结果转换为字典返回。
        return asdict(result)

    def filter_rag_chunks(
        self,
        context: UserContext,
        chunks: list[dict],
    ) -> list[dict]:
        """过滤 RAG 检索结果，返回通过检查的文本分块。"""

        return self.rag_guard.filter_chunks(
            context=context,
            chunks=chunks,
        )

    def check_tool_call(
        self,
        context: UserContext,
        tool_name: str,
        arguments: dict,
    ) -> dict:
        """检查普通工具调用，必要时创建审批请求。"""

        # 根据工具策略检查角色、权限和审批要求。
        result = self.tool_guard.check_tool_call(
            context=context,
            tool_name=tool_name,
            arguments=arguments,
        )

        # 构造工具资源引用，供审计使用。
        resource = ResourceRef(
            resource_type=ResourceType.TOOL,
            resource_id=tool_name,
            tenant_id=context.tenant_id,
        )

        # 记录工具调用的权限决策及传入参数。
        audit_logger.record(
            context=context,
            resource=resource,
            action="call",
            decision=result.decision,
            reason=result.reason,
            metadata={
                "arguments": arguments,
            },
        )

        # 如果检查结果要求审批，创建审批请求。
        if result.required_approval:
            approval = approval_service.create_approval(
                tenant_id=context.tenant_id,
                requester_user_id=context.user_id,
                resource_type=ResourceType.TOOL,
                resource_id=tool_name,
                action="call",
                arguments=arguments,
                risk_level=RiskLevel.HIGH,
            )

            # 将检查结果和审批请求一起返回。
            data = asdict(result)
            data["approval"] = asdict(approval)
            return data

        return asdict(result)

    def check_mcp_tool_call(
        self,
        context: UserContext,
        server_name: str,
        tool_name: str,
        arguments: dict,
    ) -> dict:
        """检查 MCP 工具调用，必要时创建审批请求。"""

        result = self.mcp_guard.check_mcp_tool_call(
            context=context,
            server_name=server_name,
            tool_name=tool_name,
            arguments=arguments,
        )

        # 使用“服务名.工具名”作为 MCP 工具资源 ID。
        resource = ResourceRef(
            resource_type=ResourceType.MCP_TOOL,
            resource_id=f"{server_name}.{tool_name}",
            tenant_id=context.tenant_id,
        )

        # 记录权限决策和工具调用参数。
        audit_logger.record(
            context=context,
            resource=resource,
            action="call",
            decision=result.decision,
            reason=result.reason,
            metadata={
                "arguments": arguments,
            },
        )

        # 需要审批时，创建对应的 MCP 工具审批请求。
        if result.required_approval:
            approval = approval_service.create_approval(
                tenant_id=context.tenant_id,
                requester_user_id=context.user_id,
                resource_type=ResourceType.MCP_TOOL,
                resource_id=f"{server_name}.{tool_name}",
                action="call",
                arguments=arguments,
                risk_level=RiskLevel.HIGH,
            )

            data = asdict(result)
            data["approval"] = asdict(approval)
            return data

        return asdict(result)

    def check_mcp_resource_read(
        self,
        context: UserContext,
        server_name: str,
        resource_uri: str,
    ) -> dict:
        """检查当前用户是否可以读取指定 MCP 资源。"""

        result = self.mcp_guard.check_mcp_resource_read(
            context=context,
            server_name=server_name,
            resource_uri=resource_uri,
        )

        # 使用“服务名.资源 URI”作为审计中的资源 ID。
        resource = ResourceRef(
            resource_type=ResourceType.MCP_RESOURCE,
            resource_id=f"{server_name}.{resource_uri}",
            tenant_id=context.tenant_id,
        )

        # 记录 MCP 资源读取的权限决策。
        audit_logger.record(
            context=context,
            resource=resource,
            action="read",
            decision=result.decision,
            reason=result.reason,
        )

        return asdict(result)

    def approve(
        self,
        approval_id: str,
        approved_by: str,
    ) -> dict:
        """通过指定审批，并以字典形式返回更新后的请求。"""

        return asdict(
            approval_service.approve(
                approval_id=approval_id,
                approved_by=approved_by,
            )
        )

    def list_approvals(self) -> list[dict]:
        """返回当前审批服务中的所有审批请求。"""

        return [
            asdict(item)
            for item in approval_service.list_all()
        ]

    def list_audit_events(self) -> list[dict]:
        """返回当前审计记录器中的所有事件。"""

        return audit_logger.list_events()


# 创建模块级服务实例，供其他代码导入调用。
ai_permission_service = AIPermissionService()