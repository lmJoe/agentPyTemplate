from app.ai_permissions.policies import MCP_POLICIES
from app.ai_permissions.schemas import (
    PermissionCheckResult,  # 权限检查结果
    PermissionDecision,     # 权限决策枚举
    RiskLevel,              # 风险等级枚举
    UserContext,            # 用户上下文
)

# 代码用于检查用户是否可以调用 MCP 工具或读取 MCP 资源。它先按服务名和目标名称查找策略，再检查角色、权限和审批要求。
# 判断流程
# | 顺序 | 检查内容 | 结果 |
# |---|---|---|
# | 1 | 根据服务名和工具名，或服务名和资源 URI 查找策略 | 找不到则拒绝 |
# | 2 | 用户是否拥有至少一个策略允许的角色 | 没有则拒绝 |
# | 3 | 用户是否拥有策略要求的全部权限 | 缺少任一权限则拒绝 |
# | 4 | 策略是否要求审批，或风险等级是否为 `HIGH` | 是则返回需要审批 |
# | 5 | 以上检查通过且不需要审批 | 允许操作 |

class MCPPermissionGuard:
    """检查 MCP 工具调用和 MCP 资源读取的权限。"""

    def check_mcp_tool_call(
        self,
        context: UserContext,
        server_name: str,
        tool_name: str,
        arguments: dict,
    ) -> PermissionCheckResult:
        """检查用户是否可以调用指定 MCP 服务中的工具。"""

        # 根据服务名和工具名查找匹配的策略。
        # 找不到匹配项时，next 返回 None。
        policy = next(
            (
                item for item in MCP_POLICIES
                if item.server_name == server_name
                and item.tool_name == tool_name
            ),
            None,
        )

        # 工具没有注册权限策略时，默认拒绝。
        if not policy:
            return PermissionCheckResult(
                decision=PermissionDecision.DENY,
                allowed=False,
                reason=f"MCP Tool 未注册权限策略：{server_name}.{tool_name}",
            )

        # 找到策略后，交给公共方法检查角色、权限和审批要求。
        return self._check_policy(
            context=context,
            policy=policy,
            resource_name=f"{server_name}.{tool_name}",
        )

    def check_mcp_resource_read(
        self,
        context: UserContext,
        server_name: str,
        resource_uri: str,
    ) -> PermissionCheckResult:
        """检查用户是否可以读取指定 MCP 服务中的资源。"""

        # 根据服务名和资源 URI 查找匹配的策略。
        policy = next(
            (
                item for item in MCP_POLICIES
                if item.server_name == server_name
                and item.resource_uri == resource_uri
            ),
            None,
        )

        # 资源没有注册权限策略时，默认拒绝。
        if not policy:
            return PermissionCheckResult(
                decision=PermissionDecision.DENY,
                allowed=False,
                reason=f"MCP Resource 未注册权限策略：{server_name}.{resource_uri}",
            )

        # 找到策略后，使用与工具调用相同的权限检查逻辑。
        return self._check_policy(
            context=context,
            policy=policy,
            resource_name=f"{server_name}.{resource_uri}",
        )

    def _check_policy(
        self,
        context: UserContext,
        policy,
        resource_name: str,
    ) -> PermissionCheckResult:
        """检查一条 MCP 策略中的角色、权限和审批要求。"""

        # 1. 用户角色与策略允许的角色必须至少有一个交集。
        if not set(context.roles) & set(policy.allowed_roles):
            return PermissionCheckResult(
                decision=PermissionDecision.DENY,
                allowed=False,
                reason=f"当前角色无权访问 MCP 资源：{resource_name}",
                matched_policy=resource_name,
            )

        # 2. 找出策略要求、但当前用户没有的权限。
        missing_permissions = [
            permission
            for permission in policy.required_permissions
            if permission not in context.permissions
        ]

        # 缺少任一所需权限时，拒绝访问。
        if missing_permissions:
            return PermissionCheckResult(
                decision=PermissionDecision.DENY,
                allowed=False,
                reason=f"缺少 MCP 权限：{missing_permissions}",
                matched_policy=resource_name,
            )

        # 3. 策略要求审批，或者风险等级为 HIGH 时，
        #    返回“需要审批”，暂不允许直接执行。
        if policy.requires_approval or policy.risk_level == RiskLevel.HIGH:
            return PermissionCheckResult(
                decision=PermissionDecision.NEED_APPROVAL,
                allowed=False,
                reason=f"高风险 MCP 操作需要审批：{resource_name}",
                required_approval=True,
                matched_policy=resource_name,
            )

        # 4. 角色和权限检查通过，且不需要审批时，允许访问。
        return PermissionCheckResult(
            decision=PermissionDecision.ALLOW,
            allowed=True,
            reason=f"MCP 权限通过：{resource_name}",
            matched_policy=resource_name,
        )