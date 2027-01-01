from app.ai_permissions.policies import TOOL_POLICIES
from app.ai_permissions.schemas import (
    PermissionCheckResult,  # 权限检查结果
    PermissionDecision,     # 权限决策枚举
    RiskLevel,              # 风险等级枚举
    UserContext,            # 用户上下文
)

# 现了一个普通工具的权限检查器。它根据工具名查找策略，依次检查用户角色和所需权限，再判断是否需要审批。
# 判断流程
# | 顺序 | 检查内容 | 不满足时的结果 |
# |---|---|---|
# | 1 | 工具是否配置了权限策略 | 拒绝调用 |
# | 2 | 用户是否拥有至少一个允许的角色 | 拒绝调用 |
# | 3 | 用户是否拥有策略要求的全部权限 | 拒绝调用 |
# | 4 | 是否要求审批，或风险等级是否为 `HIGH` | 返回需要审批，暂不允许执行 |
# | 5 | 以上检查均通过 | 允许调用 |

class ToolPermissionGuard:
    """检查当前用户是否可以调用指定工具。"""

    def check_tool_call(
        self,
        context: UserContext,
        tool_name: str,
        arguments: dict,
    ) -> PermissionCheckResult:
        """根据工具策略检查角色、权限和审批要求。"""

        # 1. 根据工具名称查找对应的权限策略。
        #    next(..., None) 表示找不到时返回 None。
        policy = next(
            (
                item for item in TOOL_POLICIES
                if item.tool_name == tool_name
            ),
            None,
        )

        # 没有注册策略的工具默认拒绝调用。
        if not policy:
            return PermissionCheckResult(
                decision=PermissionDecision.DENY,
                allowed=False,
                reason=f"工具未注册权限策略：{tool_name}",
            )

        # 2. 用户角色和策略允许的角色必须至少有一个交集。
        if not set(context.roles) & set(policy.allowed_roles):
            return PermissionCheckResult(
                decision=PermissionDecision.DENY,
                allowed=False,
                reason=f"当前角色无权调用工具：{tool_name}",
                matched_policy=tool_name,
            )

        # 3. 找出策略要求、但当前用户没有的权限。
        missing_permissions = [
            permission
            for permission in policy.required_permissions
            if permission not in context.permissions
        ]

        # 只要缺少任一所需权限，就拒绝调用。
        if missing_permissions:
            return PermissionCheckResult(
                decision=PermissionDecision.DENY,
                allowed=False,
                reason=f"缺少工具权限：{missing_permissions}",
                matched_policy=tool_name,
            )

        # 4. 策略明确要求审批，或者工具风险等级为 HIGH 时，
        #    返回“需要审批”，当前不允许直接执行。
        if policy.requires_approval or policy.risk_level == RiskLevel.HIGH:
            return PermissionCheckResult(
                decision=PermissionDecision.NEED_APPROVAL,
                allowed=False,
                reason=f"高风险工具需要审批：{tool_name}",
                required_approval=True,
                matched_policy=tool_name,
            )

        # 5. 角色和权限检查通过，且不需要审批时，允许调用。
        return PermissionCheckResult(
            decision=PermissionDecision.ALLOW,
            allowed=True,
            reason=f"工具调用权限通过：{tool_name}",
            matched_policy=tool_name,
        )