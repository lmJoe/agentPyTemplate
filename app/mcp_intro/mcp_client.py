# 导入教学版 MCP 服务器
from app.mcp_intro.mcp_server import TeachingMCPServer

# 导入 MCP 相关的数据模型
from app.mcp_intro.schemas import (
    MCPResource,    # 资源对象
    MCPToolCall,    # 工具调用请求
    MCPToolResult,  # 工具执行结果
)

# 这个client做了几件事
# initialize：
# 拿到 server manifest

# list_tools：
# 发现工具

# call_tool：
# 调用工具

# list_resources：
# 发现资源

# read_resource：
# 读取资源

# list_prompts：
# 发现 Prompt 模板

# get_prompt：
# 获取渲染后的 Prompt
# 真实 MCP 中 Client 和 Server 之间会通过协议通信。


class TeachingMCPClient:
    """
    教学版 MCP Client。

    真实 MCP Client 会通过 stdio / HTTP 等 transport 和 server 通信。
    这里为了教学，直接持有 server 实例。
    """

    # 初始化 MCP 客户端
    def __init__(
        self,
        server: TeachingMCPServer,  # 接收外部传入的 MCP 服务器实例
    ):
        # 保存服务器实例，方便后续调用服务器中的方法
        self.server = server

    # 初始化客户端，获取服务器的完整能力清单
    def initialize(self) -> dict:
        # 返回服务器基本信息、工具列表、资源列表和提示词列表
        # 以字典形式返回
        return self.server.manifest_as_dict()

    # ========================================================
    # 1. 工具（Tools）相关操作
    # ========================================================

    # 获取服务器提供的所有工具列表
    def list_tools(self) -> list[dict]:
        # 调用服务器的 list_tools() 方法
        return self.server.list_tools()

    # 调用指定工具
    def call_tool(
        self,
        name: str,                # 工具名称，例如 query_order
        arguments: dict,          # 工具参数，例如 {"order_id": "001"}
        confirmed: bool = False,  # 是否已经人工确认，默认为否
    ) -> MCPToolResult:

        # 调用服务器的工具执行方法，并返回执行结果
        return self.server.call_tool(

            # 将工具名称和参数封装成统一的 MCPToolCall 请求对象
            MCPToolCall(
                name=name,
                arguments=arguments,
            ),

            # 将人工确认标记传递给服务器
            # 服务器会根据该标记判断是否允许执行高风险操作
            confirmed=confirmed,
        )

    # ========================================================
    # 2. 资源（Resources）相关操作
    # ========================================================

    # 获取服务器提供的所有资源列表
    def list_resources(self) -> list[dict]:
        # 返回资源的 URI、名称、描述、内容格式等基本信息
        return self.server.list_resources()

    # 根据 URI 读取指定资源
    def read_resource(
        self,
        uri: str,  # 资源唯一标识，例如 kb://refund-policy
    ) -> MCPResource:

        # 调用服务器的资源读取方法
        # 返回包含实际正文内容的资源对象
        return self.server.read_resource(uri)

    # ========================================================
    # 3. 提示词（Prompts）相关操作
    # ========================================================

    # 获取服务器提供的所有提示词模板列表
    def list_prompts(self) -> list[dict]:
        # 返回提示词名称、描述以及所需参数
        return self.server.list_prompts()

    # 根据模板名称和参数获取完整的提示词
    def get_prompt(
        self,
        name: str,        # 提示词模板名称
        arguments: dict,  # 用于替换模板占位符的参数
    ) -> str:

        # 将模板名称和参数传递给服务器
        # 由服务器完成占位符替换，并返回最终提示词
        return self.server.get_prompt(
            name=name,
            arguments=arguments,
        )