import uuid  # 用于生成唯一的审批请求 ID

# 导入 MCP 审批请求的数据模型
from app.agent_mcp.schemas import MCPApprovalRequest

# 实现了一个基于内存的 MCP 工具调用审批管理器，主要用于 AI Agent 调用高风险工具时的人工审批场景

class MCPApprovalStore:
    """
    MCP 审批存储管理类。

    负责管理 MCP 工具调用的审批请求，包括：
    1. 创建审批请求
    2. 查询审批请求
    3. 通过审批请求
    4. 拒绝审批请求
    5. 获取所有审批请求

    当前使用内存字典存储数据，服务重启后数据会丢失。
    """

    def __init__(self):
        """
        初始化审批请求存储容器。
        """

        # 使用字典保存所有审批请求
        # key：审批请求的唯一 ID（approval_id）
        # value：审批请求对象（MCPApprovalRequest）
        self.approvals: dict[str, MCPApprovalRequest] = {}

    def create_approval(
        self,
        user_id: str,              # 发起请求的用户 ID
        tenant_id: str,            # 用户所属的租户 ID
        tool_name: str,            # 需要调用的 MCP 工具名称
        arguments: dict,           # 调用工具时传入的参数
        reason: str,               # 需要进行审批的原因
        risk_level: str = "high",  # 风险等级，默认为高风险
    ) -> MCPApprovalRequest:
        """
        创建一个新的 MCP 审批请求。

        返回：
            MCPApprovalRequest：创建成功的审批请求对象。
        """

        # 实例化审批请求数据模型
        approval = MCPApprovalRequest(
            # 生成审批请求 ID
            # uuid.uuid4() 生成随机 UUID
            # .hex 转换为不包含连字符的十六进制字符串
            # [:12] 截取前 12 位
            # 最终格式示例：approval_a1b2c3d4e5f6
            approval_id=f"approval_{uuid.uuid4().hex[:12]}",

            # 保存用户和租户信息
            user_id=user_id,
            tenant_id=tenant_id,

            # 保存待调用的工具名称及参数
            tool_name=tool_name,
            arguments=arguments,

            # 保存审批原因及风险等级
            reason=reason,
            risk_level=risk_level,

            # 新创建的审批请求默认处于待审批状态
            status="pending",
        )

        # 将审批请求保存到内存字典中
        # 使用 approval_id 作为字典的键，方便后续查询
        self.approvals[approval.approval_id] = approval

        # 返回创建好的审批请求对象
        return approval

    def get(
        self,
        approval_id: str,
    ) -> MCPApprovalRequest | None:
        """
        根据审批 ID 查询审批请求。

        参数：
            approval_id：审批请求的唯一标识。

        返回：
            找到时返回审批请求对象。
            未找到时返回 None。
        """

        # 使用字典的 get() 方法查询
        # 如果指定的 key 不存在，则返回 None，避免抛出 KeyError
        return self.approvals.get(approval_id)

    def approve(
        self,
        approval_id: str,
    ) -> MCPApprovalRequest:
        """
        通过指定的审批请求。

        将审批状态修改为 approved。
        """

        # 根据审批 ID 查询审批请求
        approval = self.approvals.get(approval_id)

        # 如果审批请求不存在，则抛出异常
        if not approval:
            raise ValueError(
                f"Approval 不存在：{approval_id}"
            )

        # 将审批状态修改为已通过
        # 由于字典中保存的是同一个对象，因此修改会直接生效
        approval.status = "approved"

        # 返回更新后的审批请求对象
        return approval

    def reject(
        self,
        approval_id: str,
    ) -> MCPApprovalRequest:
        """
        拒绝指定的审批请求。

        将审批状态修改为 rejected。
        """

        # 根据审批 ID 查询审批请求
        approval = self.approvals.get(approval_id)

        # 如果审批请求不存在，则抛出异常
        if not approval:
            raise ValueError(
                f"Approval 不存在：{approval_id}"
            )

        # 将审批状态修改为已拒绝
        approval.status = "rejected"

        # 返回更新后的审批请求对象
        return approval

    def list_all(self) -> list[MCPApprovalRequest]:
        """
        获取当前存储的所有审批请求。

        返回：
            包含所有审批请求对象的列表。
        """

        # values() 获取字典中的所有审批请求对象
        # list() 将其转换为列表并返回
        return list(self.approvals.values())


# 创建一个模块级全局审批存储实例
# 其他模块可以直接导入该实例，操作同一进程中的审批数据
mcp_approval_store = MCPApprovalStore()