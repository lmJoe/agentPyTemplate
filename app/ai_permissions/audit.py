import uuid
from dataclasses import asdict

from app.ai_permissions.schemas import (
    AuditEvent,          # 审计事件的数据结构
    PermissionDecision,  # 权限决策枚举
    ResourceRef,         # 资源引用
    UserContext,         # 用户上下文
)

# 代码实现了一个基础审计记录器，用来记录用户对资源执行操作时的权限决策，并支持查询和清空记录。审计事件保存在当前实例的内存列表中。
# 主要流程
# 1. 调用 record，传入用户、资源、操作和权限决策，创建一条 AuditEvent。
# 2. 调用 list_events，将当前保存的事件转换为字典列表。
# 3. 调用 clear，清空当前实例中的全部事件。

class AuditLogger:
    """记录并管理保存在内存中的审计事件。"""

    def __init__(self):
        # 保存当前记录器实例产生的审计事件。
        self.events: list[AuditEvent] = []

    def record(
        self,
        context: UserContext,
        resource: ResourceRef,
        action: str,
        decision: PermissionDecision,
        reason: str,
        metadata: dict | None = None,
    ) -> AuditEvent:
        """创建并保存一条审计事件。"""

        event = AuditEvent(
            # 根据随机 UUID 生成事件 ID，使用前 12 位十六进制字符。
            event_id=f"audit_{uuid.uuid4().hex[:12]}",

            # 从用户上下文中记录租户和用户。
            tenant_id=context.tenant_id,
            user_id=context.user_id,

            # 从资源引用中记录资源类型和资源 ID。
            resource_type=resource.resource_type,
            resource_id=resource.resource_id,

            action=action,      # 请求或执行的操作
            decision=decision,  # 权限决策结果
            reason=reason,      # 决策原因

            # metadata 为 None 或空字典时，使用一个新的空字典。
            metadata=metadata or {},
        )

        # 将事件追加到内存列表。
        self.events.append(event)

        return event

    def list_events(self) -> list[dict]:
        """将当前保存的审计事件转换为字典列表并返回。"""

        return [
            asdict(event)
            for event in self.events
        ]

    def clear(self) -> None:
        """清空当前实例中的所有审计事件。"""

        self.events.clear()


# 创建模块级记录器实例，供其他代码导入使用。
audit_logger = AuditLogger()