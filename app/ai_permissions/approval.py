import uuid

from app.ai_permissions.schemas import (
    ApprovalRequest,  # 审批请求的数据结构
    ResourceType,     # 资源类型枚举
    RiskLevel,        # 风险等级枚举
)

# 代码实现了一个基础审批服务，可以创建、通过、拒绝和查询审批请求。审批数据保存在服务实例的内存字典中。
# 主要流程
# 1. 调用 create_approval 创建请求。根据此前的 ApprovalRequest 定义，新请求默认为 pending 状态。
# 2. 调用 approve 或 reject，按审批 ID 更新状态并记录处理人。
# 3. 使用 get 查询单条记录，或使用 list_all 获取当前实例中的全部记录。

class ApprovalService:
    """管理保存在内存中的审批请求。"""

    def __init__(self):
        # 以审批 ID 为键、ApprovalRequest 对象为值保存审批记录。
        self.approvals: dict[str, ApprovalRequest] = {}

    def create_approval(
        self,
        tenant_id: str,
        requester_user_id: str,
        resource_type: ResourceType,
        resource_id: str,
        action: str,
        arguments: dict,
        risk_level: RiskLevel,
    ) -> ApprovalRequest:
        """创建一条审批请求，并返回该请求。"""

        approval = ApprovalRequest(
            # 根据随机 UUID 生成审批 ID，使用前 12 位十六进制字符。
            approval_id=f"approval_{uuid.uuid4().hex[:12]}",
            tenant_id=tenant_id,                  # 所属租户
            requester_user_id=requester_user_id,  # 申请人
            resource_type=resource_type,          # 目标资源类型
            resource_id=resource_id,              # 目标资源 ID
            action=action,                        # 请求执行的操作
            arguments=arguments,                  # 操作参数
            risk_level=risk_level,                # 风险等级
            # status 和 approved_by 使用 ApprovalRequest 中定义的默认值。
        )

        # 将审批请求保存到当前服务实例的内存字典中。
        self.approvals[approval.approval_id] = approval

        return approval

    def approve(
        self,
        approval_id: str,
        approved_by: str,
    ) -> ApprovalRequest:
        """将指定审批请求标记为已通过。"""

        # 按审批 ID 查找请求。
        approval = self.approvals.get(approval_id)

        # 未找到时抛出异常。
        if not approval:
            raise ValueError(f"审批不存在：{approval_id}")

        # 更新状态和审批人，并返回更新后的对象。
        approval.status = "approved"
        approval.approved_by = approved_by

        return approval

    def reject(
        self,
        approval_id: str,
        approved_by: str,
    ) -> ApprovalRequest:
        """将指定审批请求标记为已拒绝。"""

        approval = self.approvals.get(approval_id)

        if not approval:
            raise ValueError(f"审批不存在：{approval_id}")

        # 拒绝时也使用 approved_by 字段记录处理人。
        approval.status = "rejected"
        approval.approved_by = approved_by

        return approval

    def get(
        self,
        approval_id: str,
    ) -> ApprovalRequest | None:
        """按 ID 查询审批请求；不存在时返回 None。"""

        return self.approvals.get(approval_id)

    def list_all(self) -> list[ApprovalRequest]:
        """返回当前服务实例中保存的所有审批请求。"""

        return list(self.approvals.values())


# 创建一个模块级服务实例，供其他代码导入使用。
approval_service = ApprovalService()