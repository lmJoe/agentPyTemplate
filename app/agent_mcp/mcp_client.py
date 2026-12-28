# 从 Agent MCP 数据模型模块中导入数据类
from app.agent_mcp.schemas import (
    MCPDiscoveredTool,       # MCP 工具发现模型，描述工具的基本信息
    MCPToolExecutionResult,  # MCP 工具执行结果模型，封装工具执行结果
)

# 导入本地开发版 MCP Server 的服务实例
# 该服务负责提供工具列表、执行工具、读取资源、渲染提示词等能力
from app.mcp_server_dev.service import mcp_server_dev_service

# 类可以理解为 Agent 与 MCP Server 之间的适配层（Adapter）

class LocalEnterpriseMCPClient:
    """
    教学版、本地运行的企业级 MCP Client。

    主要职责：
    1. 获取 MCP Server 提供的工具列表
    2. 调用 MCP Server 中的具体工具
    3. 获取 MCP Server 提供的资源列表
    4. 读取指定资源的内容
    5. 获取提示词模板列表
    6. 根据参数渲染提示词模板
    7. 查询工具的风险等级
    8. 将服务端返回的字典转换为 Agent 使用的数据模型

    当前教学版本直接调用本地 Python 服务对象，
    没有实际建立 MCP 协议会话，也没有进行网络通信。

    真实项目中，可以将底层调用替换为：

    1. MCP Python SDK ClientSession
       使用 MCP 官方 Python SDK 建立客户端会话。

    2. langchain-mcp-adapters
       将 MCP 工具接入 LangChain 等 Agent 框架。

    3. 自研 MCP Gateway Client
       通过企业统一的 MCP 网关访问不同的 MCP Server。
    """

    def list_tools(
        self,
        role: str,
    ) -> list[MCPDiscoveredTool]:
        """
        获取当前角色对应的 MCP 工具列表。

        参数：
            role:
                当前用户角色。
                例如 customer_service、admin、finance。

        返回：
            list[MCPDiscoveredTool]:
                MCP 工具对象列表。

        作用：
            向 MCP Server 查询工具信息，
            并将服务端返回的字典列表转换为标准数据类对象，
            方便 Agent 后续进行工具选择和风险判断。
        """

        # 调用本地 MCP Server 服务
        # 将当前用户角色传递给服务端
        # 具体的工具可见性和角色过滤规则由服务端决定
        tools = mcp_server_dev_service.list_tools(role)

        # 使用列表推导式，将服务端返回的每个字典
        # 转换为一个 MCPDiscoveredTool 数据类实例
        return [
            MCPDiscoveredTool(

                # 工具名称，例如 get_order
                name=item["name"],

                # 工具功能描述，帮助 Agent 理解工具用途
                description=item["description"],

                # 工具风险等级，例如 low、medium、high
                risk_level=item["risk_level"],

                # 是否为只读工具
                # True 表示只读取数据
                # False 表示可能修改业务数据
                read_only=item["read_only"],

                # 调用工具所要求的角色列表
                # 例如 ["admin", "finance"]
                required_roles=item["required_roles"],
            )

            # 遍历服务端返回的所有工具信息
            for item in tools
        ]

    def call_tool(
        self,
        tool_name: str,
        arguments: dict,
        role: str,
        user_id: str,
        tenant_id: str,
        confirmed: bool = False,
    ) -> MCPToolExecutionResult:
        """
        调用指定的 MCP 工具，并封装执行结果。

        参数：
            tool_name:
                需要调用的工具名称。
                例如 get_order、refund_order。

            arguments:
                工具执行所需要的参数。
                例如 {"order_id": "10001"}。

            role:
                当前用户角色，用于服务端权限判断。

            user_id:
                当前用户 ID，可用于身份关联和操作审计。

            tenant_id:
                当前租户 ID，可用于多租户数据隔离。

            confirmed:
                当前操作是否已经确认，默认为 False。
                对于退款等高风险操作，可以传递确认标记。
                具体的审批有效性需要由可信业务逻辑验证。

        返回：
            MCPToolExecutionResult:
                标准化后的工具执行结果对象。
        """

        # 调用本地 MCP Server 中的工具执行方法
        # 实际的业务逻辑由 MCP Server 服务负责处理
        result = mcp_server_dev_service.call_tool(

            # 指定需要执行的工具
            tool_name=tool_name,

            # 工具所需要的业务参数
            arguments=arguments,

            # 当前用户角色
            role=role,

            # 当前用户身份标识
            user_id=user_id,

            # 当前用户所属租户
            tenant_id=tenant_id,

            # 当前操作的确认标记
            confirmed=confirmed,
        )

        # 将服务端返回的字典转换为标准的工具执行结果对象
        return MCPToolExecutionResult(

            # 记录本次执行的工具名称
            tool_name=tool_name,

            # 获取工具是否执行成功
            # success 是必需字段，如果不存在会抛出 KeyError
            success=result["success"],

            # 获取工具返回的业务数据
            # 如果 result 字段不存在，则默认返回 None
            result=result.get("result"),

            # 获取工具执行失败时的错误信息
            # 如果 error_message 字段不存在，则默认返回 None
            error_message=result.get("error_message"),

            # 调用当前类的内部方法，查询工具风险等级
            # 注意：这里是在工具调用之后查询风险等级
            risk_level=self._get_risk_level(
                tool_name=tool_name,
                role=role,
            ),

            # 记录本次调用传入的确认标记
            # 该值本身不能证明审批已经通过
            confirmed=confirmed,
        )

    def list_resources(
        self,
        role: str,
    ) -> list[dict]:
        """
        获取当前角色对应的 MCP 资源列表。

        参数：
            role:
                当前用户角色。

        返回：
            list[dict]:
                资源信息组成的字典列表。

        资源可能包括：
            1. 企业业务政策
            2. 退款规则
            3. 产品说明文档
            4. 客服知识库
            5. 常见问题解答

        作用：
            让 Agent 了解 MCP Server 提供了哪些资源。
        """

        # 直接调用服务端的资源列表查询方法
        # 将用户角色传递给服务端
        # 此处直接返回服务端数据，不进行数据模型转换
        return mcp_server_dev_service.list_resources(role)

    def read_resource(
        self,
        uri: str,
        role: str,
    ) -> dict:
        """
        根据资源 URI 读取指定的 MCP 资源内容。

        参数：
            uri:
                资源的统一标识符，用于定位具体资源。
                例如 policy://refund。

            role:
                当前用户角色。

        返回：
            dict:
                服务端返回的资源内容及相关信息。

        作用：
            获取业务知识或文档内容，
            为大语言模型提供回答问题所需要的上下文。
        """

        # 根据资源 URI 和用户角色读取资源
        return mcp_server_dev_service.read_resource(

            # 指定需要读取的资源
            uri=uri,

            # 将用户角色传递给服务端
            role=role,
        )

    def list_prompts(self) -> list[dict]:
        """
        获取 MCP Server 提供的提示词模板列表。

        返回：
            list[dict]:
                提示词模板的相关信息。

        提示词模板可能包括：
            1. 订单查询回答模板
            2. 客服回复模板
            3. 退款政策解释模板
            4. 投诉处理模板

        作用：
            让 Agent 了解当前有哪些可复用的提示词模板。
        """

        # 调用服务端方法，获取所有可用提示词模板
        # 当前方法没有传递角色参数
        return mcp_server_dev_service.list_prompts()

    def render_prompt(
        self,
        name: str,
        arguments: dict,
    ) -> str:
        """
        根据提示词模板名称和参数，生成完整的提示词。

        参数：
            name:
                提示词模板名称。
                例如 order_reply。

            arguments:
                模板中需要填充的变量。
                例如：
                {
                    "order_id": "10001",
                    "status": "已发货"
                }

        返回：
            str:
                填充参数后的完整提示词文本。

        作用：
            将动态业务数据填充到预先定义的提示词模板中，
            方便后续交给大语言模型生成回答。
        """

        # 调用服务端的提示词渲染方法
        return mcp_server_dev_service.render_prompt(

            # 指定提示词模板名称
            name=name,

            # 指定模板变量及其对应的值
            arguments=arguments,
        )

    def _get_risk_level(
        self,
        tool_name: str,
        role: str,
    ) -> str:
        """
        获取指定工具的风险等级。

        参数：
            tool_name:
                工具名称。

            role:
                当前用户角色。

        返回：
            str:
                工具风险等级，例如 low、medium、high。

        风险等级获取逻辑：
            1. 优先从服务端返回的工具列表中获取风险等级。
            2. 如果没有找到工具，并且工具为 refund_order，
               则默认返回 high。
            3. 其他未找到的工具默认返回 low。

        方法名前的下划线表示这是一个内部辅助方法，
        按照 Python 命名约定，主要供当前类内部使用。
        """

        # 获取当前角色对应的所有工具
        # 遍历工具列表，查找目标工具
        for tool in mcp_server_dev_service.list_tools(role):

            # 判断当前工具名称是否与目标工具名称相同
            if tool["name"] == tool_name:

                # 如果找到目标工具，直接返回其风险等级
                return tool["risk_level"]

        # 如果在工具列表中没有找到目标工具，
        # 但目标工具是订单退款，则将其视为高风险操作
        if tool_name == "refund_order":
            return "high"

        # 如果以上条件均不满足，则默认返回低风险
        # 教学版采用该默认值，生产环境建议对未知工具单独处理
        return "low"