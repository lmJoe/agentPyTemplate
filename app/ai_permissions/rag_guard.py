from app.ai_permissions.policies import KB_POLICIES
from app.ai_permissions.schemas import (
    KnowledgeBaseAccessPolicy,  # 知识库访问策略
    PermissionCheckResult,      # 权限检查结果
    PermissionDecision,         # 权限决策枚举
    ResourceRef,                # 资源引用
    ResourceType,               # 资源类型枚举
    UserContext,                # 用户上下文
)


# 码为 RAG（检索增强生成）流程提供了基础权限检查：它根据用户角色确定可访问的知识库，过滤检索到的文本分块，并检查文档是否满足读取条件。
# 各方法的作用
# - get_allowed_kb_ids：遍历知识库策略，返回符合 _match_policy 条件的知识库 ID。
# - filter_chunks：逐条检查文本分块的租户、知识库、敏感级别和部门信息，返回通过检查的分块。
# - check_document_read：检查资源类型、租户、文档敏感级别及所属部门，返回允许或拒绝结果。
# - _match_policy：要求用户至少拥有一个策略允许的角色，并比较用户与策略的最高敏感级别。


class RAGPermissionGuard:
    """为知识库检索和文档读取提供基础权限检查。"""

    def get_allowed_kb_ids(
        self,
        context: UserContext,
    ) -> list[str]:
        """返回当前用户匹配到的知识库 ID。"""

        allowed: list[str] = []

        # 遍历所有知识库策略。
        for policy in KB_POLICIES:
            # 策略匹配成功时，记录对应的知识库 ID。
            if self._match_policy(context, policy):
                allowed.append(policy.knowledge_base_id)

        return allowed

    def filter_chunks(
        self,
        context: UserContext,
        chunks: list[dict],
    ) -> list[dict]:
        """过滤检索结果，只返回通过当前检查条件的文本分块。"""

        # 转为集合，便于检查分块所属知识库是否在允许列表中。
        allowed_kb_ids = set(
            self.get_allowed_kb_ids(context)
        )

        result = []

        for chunk in chunks:
            # 1. 过滤掉不属于当前用户租户的分块。
            if chunk["tenant_id"] != context.tenant_id:
                continue

            # 2. 过滤掉不在允许访问的知识库中的分块。
            if chunk["knowledge_base_id"] not in allowed_kb_ids:
                continue

            # 3. 过滤掉敏感级别超过用户上限的分块。
            #    如果分块没有指定敏感级别，按 1 处理。
            if chunk.get("sensitivity_level", 1) > context.max_sensitivity_level:
                continue

            # 4. 对设置为部门可见且指定了部门的分块，
            #    如果用户不属于该部门，则过滤掉。
            if (
                chunk.get("department_id")
                and chunk["department_id"] not in context.departments
                and chunk.get("visibility") == "department"
            ):
                continue

            # 通过上述检查的分块加入结果。
            result.append(chunk)

        return result

    def check_document_read(
        self,
        context: UserContext,
        document: ResourceRef,
    ) -> PermissionCheckResult:
        """检查文档是否满足当前实现中的读取条件。"""

        # 1. 目标资源必须是文档。
        if document.resource_type != ResourceType.DOCUMENT:
            return PermissionCheckResult(
                decision=PermissionDecision.DENY,
                allowed=False,
                reason="资源类型不是 document。",
            )

        # 2. 文档必须与用户属于同一租户。
        if document.tenant_id != context.tenant_id:
            return PermissionCheckResult(
                decision=PermissionDecision.DENY,
                allowed=False,
                reason="跨租户文档访问被拒绝。",
            )

        # 3. 文档敏感级别不能超过用户允许的最高级别。
        if document.sensitivity_level > context.max_sensitivity_level:
            return PermissionCheckResult(
                decision=PermissionDecision.DENY,
                allowed=False,
                reason="文档敏感级别超过用户权限。",
            )

        # 4. 如果文档指定了所属部门，用户必须属于该部门。
        if document.department_id and document.department_id not in context.departments:
            return PermissionCheckResult(
                decision=PermissionDecision.DENY,
                allowed=False,
                reason="用户不属于该文档部门。",
            )

        # 通过以上检查后，允许读取。
        return PermissionCheckResult(
            decision=PermissionDecision.ALLOW,
            allowed=True,
            reason="文档读取权限通过。",
        )

    def _match_policy(
        self,
        context: UserContext,
        policy: KnowledgeBaseAccessPolicy,
    ) -> bool:
        """检查用户角色和敏感级别是否满足当前策略匹配条件。"""

        return bool(
            # 用户角色与策略允许的角色至少有一个交集。
            set(context.roles) & set(policy.allowed_roles)
        ) and context.max_sensitivity_level <= policy.max_sensitivity_level
        # 同时要求用户的最高敏感级别不超过策略设置的最高敏感级别。