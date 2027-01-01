from app.ai_permissions.schemas import (
    PermissionCheckRequest,  # 权限检查请求
    PermissionCheckResult,   # 权限检查结果
    PermissionDecision,      # 权限决策枚举
    ResourceType,            # 资源类型枚举
)

# 实现了一个基础的权限检查引擎：按照固定顺序检查租户、敏感级别、显式权限、通配权限、资源所有者和部门权限，最后返回允许或拒绝。

class PermissionEngine:
    """根据用户上下文和目标资源，判断操作是否允许。"""

    def check(
        self,
        request: PermissionCheckRequest,
    ) -> PermissionCheckResult:
        """检查用户是否可以对指定资源执行请求中的操作。"""

        # 取出请求中的用户上下文和目标资源。
        context = request.context
        resource = request.resource

        # 1. 检查租户：用户和资源不属于同一租户时，直接拒绝。
        if context.tenant_id != resource.tenant_id:
            return PermissionCheckResult(
                decision=PermissionDecision.DENY,
                allowed=False,
                reason="跨租户访问被拒绝。",
            )

        # 2. 检查敏感级别：资源级别超过用户允许的最高级别时，拒绝。
        if resource.sensitivity_level > context.max_sensitivity_level:
            return PermissionCheckResult(
                decision=PermissionDecision.DENY,
                allowed=False,
                reason=(
                    f"资源敏感级别 {resource.sensitivity_level} "
                    f"超过当前用户允许级别 {context.max_sensitivity_level}。"
                ),
            )

        # 3. 生成针对具体资源的权限标识。
        # 示例：document:doc_001:read
        permission_key = self._build_permission_key(
            resource_type=resource.resource_type,
            resource_id=resource.resource_id,
            action=request.action,
        )

        # 用户拥有该资源的显式权限时，允许操作。
        if permission_key in context.permissions:
            return PermissionCheckResult(
                decision=PermissionDecision.ALLOW,
                allowed=True,
                reason=f"命中显式权限：{permission_key}",
            )

        # 4. 生成资源 ID 为 * 的通配权限标识。
        # 示例：document:*:read
        wildcard_key = self._build_permission_key(
            resource_type=resource.resource_type,
            resource_id="*",
            action=request.action,
        )

        # 用户拥有该类型资源的通配权限时，允许操作。
        if wildcard_key in context.permissions:
            return PermissionCheckResult(
                decision=PermissionDecision.ALLOW,
                allowed=True,
                reason=f"命中通配权限：{wildcard_key}",
            )

        # 5. 如果资源设置了所有者，且所有者就是当前用户，则允许操作。
        if resource.owner_user_id and resource.owner_user_id == context.user_id:
            return PermissionCheckResult(
                decision=PermissionDecision.ALLOW,
                allowed=True,
                reason="资源 owner 是当前用户。",
            )

        # 6. 检查部门级权限：
        #    资源有所属部门、用户属于该部门，并拥有对应部门权限时允许。
        #    权限标识示例：document:department:read
        if (
            resource.department_id
            and resource.department_id in context.departments
            and f"{resource.resource_type.value}:department:{request.action}" in context.permissions
        ):
            return PermissionCheckResult(
                decision=PermissionDecision.ALLOW,
                allowed=True,
                reason="命中部门级权限。",
            )

        # 7. 没有命中任何允许条件时，默认拒绝。
        return PermissionCheckResult(
            decision=PermissionDecision.DENY,
            allowed=False,
            reason="没有匹配到权限策略。",
        )

    def _build_permission_key(
        self,
        resource_type: ResourceType,
        resource_id: str,
        action: str,
    ) -> str:
        """按照“资源类型:资源 ID:操作”生成权限标识。"""
        return f"{resource_type.value}:{resource_id}:{action}"