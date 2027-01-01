# 从 Python 标准库 dataclasses 中导入 asdict 方法
# 用于将 dataclass 数据类对象转换成普通 Python 字典
# 方便后续 API 接口返回数据以及进行 JSON 序列化
from dataclasses import asdict

# 导入 Agent 核心执行器
# 负责工具路由、风险判断、审批处理、工具调用和回答生成
from app.agent_mcp.agent import AgentWithMCP

# 导入 MCP 审批管理器的全局实例
# 负责管理审批请求以及审批状态
from app.agent_mcp.approval import mcp_approval_store

# 导入本地企业 MCP 客户端
# 负责工具发现、工具调用、资源读取和提示词渲染
from app.agent_mcp.mcp_client import LocalEnterpriseMCPClient

# 导入 Agent MCP 运行请求数据模型
# 用于规范传递给 Agent 的请求参数
from app.agent_mcp.schemas import AgentMCPRunRequest


class AgentMCPService:
    """
    Agent MCP 业务服务层（Service Layer）。

    该类负责对 Agent MCP 模块的各种功能进行统一封装，
    为上层 API 接口或其他业务模块提供统一的调用入口。

    主要职责：

    1. 查询当前角色可使用的 MCP 工具
    2. 接收用户请求并执行 Agent
    3. 通过人工审批请求
    4. 拒绝人工审批请求
    5. 查询所有审批记录
    6. 读取 MCP 资源（Resource）
    7. 渲染 MCP 提示词模板（Prompt）
    8. 将 dataclass 数据对象转换为普通字典

    通过 Service 层封装，上层调用方无需直接操作
    Agent、MCP Client 和 Approval Store 等底层组件。
    """

    def __init__(self):
        """
        初始化 Agent MCP 服务所依赖的核心组件。
        """

        # 创建 Agent 核心执行器实例
        # 负责执行完整的 Agent MCP 业务流程
        self.agent = AgentWithMCP()

        # 创建本地企业 MCP 客户端实例
        # 用于直接调用工具发现、资源读取、提示词渲染等功能
        # 注意：AgentWithMCP 内部也创建了自己的 MCP 客户端实例
        self.client = LocalEnterpriseMCPClient()

    def list_tools(
        self,
        role: str = "customer_service",
    ) -> list[dict]:
        """
        查询指定角色可以使用的 MCP 工具列表。

        参数：
            role：用户角色，默认值为 customer_service（客服人员）。

        返回：
            list[dict]：工具信息组成的字典列表。
        """

        # 调用 MCP 客户端的 list_tools() 方法获取工具列表
        # 使用列表推导式遍历每一个工具对象
        # 使用 asdict() 将工具数据类对象转换成字典
        # 最终返回由多个工具字典组成的列表
        return [
            asdict(tool)
            for tool in self.client.list_tools(role)
        ]

    def run(
        self,
        user_request: str,                         # 用户输入的原始问题
        user_id: str = "anonymous",                # 用户 ID，默认为匿名用户
        tenant_id: str = "tenant_001",             # 租户 ID，默认为 tenant_001
        role: str = "customer_service",            # 用户角色，默认为客服人员
        confirmed_approval_id: str | None = None,   # 本次请求携带的审批 ID
    ) -> dict:
        """
        执行一次完整的 Agent MCP 请求。

        将上层传入的普通参数封装成 AgentMCPRunRequest 对象，
        然后交给 AgentWithMCP 执行完整的业务流程。

        参数：
            user_request：用户的原始请求。
            user_id：当前用户的唯一标识。
            tenant_id：当前用户所属的租户标识。
            role：当前用户角色，用于工具发现及权限判断。
            confirmed_approval_id：高风险工具相关的审批 ID，
                                   未提供时默认为 None。

        返回：
            dict：Agent 执行结果字典，包含运行状态、
                  用户意图、工具选择结果、工具执行结果、
                  最终回答、审批请求、上下文和执行轨迹。
        """

        # ==================================================
        # 第一步：构建 Agent 请求对象并执行 Agent
        # ==================================================

        # 创建 AgentMCPRunRequest 数据模型对象
        # 将多个独立参数统一封装成标准化的请求对象
        # 然后调用 AgentWithMCP 的 run() 方法执行请求
        result = self.agent.run(
            AgentMCPRunRequest(
                # 用户原始请求
                user_request=user_request,

                # 当前用户 ID
                user_id=user_id,

                # 当前用户所属租户 ID
                tenant_id=tenant_id,

                # 当前用户的角色
                role=role,

                # 高风险工具调用相关的审批 ID
                confirmed_approval_id=confirmed_approval_id,
            )
        )

        # ==================================================
        # 第二步：转换 Agent 执行结果
        # ==================================================

        # Agent 返回的是 AgentMCPRunResult 数据类对象
        # 使用 asdict() 将其转换为普通 Python 字典
        # 其中嵌套的 dataclass 对象也会递归转换成字典
        return asdict(result)

    def approve(
        self,
        approval_id: str,
    ) -> dict:
        """
        通过指定的 MCP 工具审批请求。

        参数：
            approval_id：需要通过的审批请求 ID。

        返回：
            dict：审批通过后的审批记录。

        注意：
            该方法只负责修改审批状态，
            不会自动执行对应的 MCP 工具。
        """

        # 调用全局审批管理器的 approve() 方法
        # 将指定审批请求的状态修改为 approved
        approval = mcp_approval_store.approve(
            approval_id
        )

        # 将审批请求数据类对象转换成字典并返回
        return asdict(approval)

    def reject(
        self,
        approval_id: str,
    ) -> dict:
        """
        拒绝指定的 MCP 工具审批请求。

        参数：
            approval_id：需要拒绝的审批请求 ID。

        返回：
            dict：审批拒绝后的审批记录。
        """

        # 调用全局审批管理器的 reject() 方法
        # 将指定审批请求的状态修改为 rejected
        approval = mcp_approval_store.reject(
            approval_id
        )

        # 将审批请求数据类对象转换成字典并返回
        return asdict(approval)

    def list_approvals(self) -> list[dict]:
        """
        获取当前审批管理器中保存的所有审批记录。

        返回：
            list[dict]：所有审批请求组成的字典列表。

        注意：
            当前实现没有根据用户、租户或审批状态进行过滤。
        """

        # 调用审批管理器的 list_all() 方法获取全部审批对象
        # 使用列表推导式遍历每一条审批记录
        # 使用 asdict() 将每个审批对象转换成字典
        return [
            asdict(item)
            for item in mcp_approval_store.list_all()
        ]

    def read_resource(
        self,
        uri: str,                         # MCP 资源的唯一标识
        role: str = "customer_service",    # 当前用户角色
    ) -> dict:
        """
        读取指定的 MCP 资源（Resource）。

        MCP Resource 可以用于提供企业内部的各种数据资源，
        例如企业制度、业务文档、知识库内容、配置数据等。

        参数：
            uri：资源的统一资源标识符。
            role：当前用户角色，用于资源访问权限判断。

        返回：
            dict：MCP 客户端返回的资源数据。
        """

        # 调用 MCP 客户端的 read_resource() 方法
        # 将资源 URI 和用户角色传递给客户端
        # 具体的资源查找与权限判断由客户端负责
        return self.client.read_resource(
            uri=uri,
            role=role,
        )

    def render_prompt(
        self,
        name: str,        # 提示词模板名称
        arguments: dict,  # 提示词模板需要的动态参数
    ) -> str:
        """
        渲染指定的 MCP 提示词模板（Prompt）。

        根据提示词模板名称和传入的参数，
        生成完整的提示词文本。

        参数：
            name：提示词模板名称。
            arguments：用于填充提示词模板的参数字典。

        返回：
            str：渲染完成的提示词字符串。
        """

        # 调用 MCP 客户端的 render_prompt() 方法
        # 根据模板名称获取对应的提示词模板
        # 再使用 arguments 中的参数填充模板
        # 最终返回生成的提示词文本
        return self.client.render_prompt(
            name=name,
            arguments=arguments,
        )


# ==========================================================
# 创建模块级全局 Agent MCP 服务实例
# ==========================================================

# 当其他模块首次导入当前模块时，创建 AgentMCPService 实例
# 其他模块可以直接导入该实例并调用相关业务方法
# 避免每次调用都手动创建 AgentMCPService 对象
agent_mcp_service = AgentMCPService()