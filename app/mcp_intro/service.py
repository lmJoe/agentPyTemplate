# 将 dataclass 数据类对象转换为字典
from dataclasses import asdict

# 导入传统的工具适配器，用于演示未使用 MCP 时的接入方式
from app.mcp_intro.legacy_tools import (
    claude_tool_adapter_for_order,     # Claude 订单查询适配器
    langchain_tool_adapter_for_order,  # LangChain 订单查询适配器
    openai_tool_adapter_for_order,     # OpenAI 订单查询适配器
)

# 导入 MCP 客户端
from app.mcp_intro.mcp_client import TeachingMCPClient

# 导入 MCP 宿主智能体
from app.mcp_intro.mcp_host import TeachingMCPHostAgent

# 导入 MCP 服务器
from app.mcp_intro.mcp_server import TeachingMCPServer


# 代码实现了一个 MCP 业务服务层（MCPIntroService），负责将前面定义的 MCP Server、MCP Client 和 MCP Host Agent 组装起来，为上层应用提供统一的调用入口。
# 主要功能包括：
# - 演示传统工具适配方式存在的重复开发问题。
# - 获取 MCP 服务器能力清单。
# - 查询和调用工具。
# - 读取资源和获取提示词。
# - 运行 Host Agent，处理用户请求。


class MCPIntroService:

    # 初始化服务，组装 MCP Server、Client 和 Host
    def __init__(self):

        # 第一步：创建 MCP 服务器，负责管理工具、资源和提示词
        self.server = TeachingMCPServer()

        # 第二步：创建 MCP 客户端，并将服务器实例传入
        # 客户端通过该实例与服务器进行交互
        self.client = TeachingMCPClient(self.server)

        # 第三步：创建 Host Agent，并将客户端实例传入
        # Host 通过客户端发现和调用服务器提供的工具
        self.host = TeachingMCPHostAgent(self.client)

    # ========================================================
    # 1. 演示不使用 MCP 时存在的问题
    # ========================================================

    def show_without_mcp_problem(
        self,
        order_id: str = "10001",  # 订单编号，默认值为 10001
    ) -> dict:

        # 使用不同平台的适配器查询同一个订单
        # 展示传统接入方式存在的重复封装问题
        return {
            "problem": "同一个订单查询能力，被不同平台重复包装。",

            # OpenAI 适配器：直接传入订单编号
            "openai_adapter": openai_tool_adapter_for_order(order_id),

            # Claude 适配器：通过字典传入订单编号
            "claude_adapter": claude_tool_adapter_for_order(
                {
                    "order_id": order_id,
                }
            ),

            # LangChain 适配器：传入订单编号，返回格式化文本
            "langchain_adapter": langchain_tool_adapter_for_order(order_id),
        }

    # ========================================================
    # 2. 获取 MCP 服务器能力清单
    # ========================================================

    def get_manifest(self) -> dict:
        # 直接调用服务器的方法，获取完整能力清单
        # 包括服务器信息、工具列表、资源列表和提示词列表
        return self.server.manifest_as_dict()

    # ========================================================
    # 3. 获取工具列表
    # ========================================================

    def list_tools(self) -> list[dict]:
        # 通过 MCP 客户端获取服务器提供的所有工具
        return self.client.list_tools()

    # ========================================================
    # 4. 调用指定工具
    # ========================================================

    def call_tool(
        self,
        name: str,                # 工具名称，例如 query_order
        arguments: dict,          # 工具参数，例如 {"order_id": "10001"}
        confirmed: bool = False,  # 是否已经人工确认
    ) -> dict:

        # 通过 MCP 客户端调用服务器中的指定工具
        result = self.client.call_tool(
            name=name,
            arguments=arguments,
            confirmed=confirmed,
        )

        # 将 MCPToolResult 数据类对象转换为字典
        # 方便上层接口直接使用和进行 JSON 序列化
        return asdict(result)

    # ========================================================
    # 5. 获取资源列表
    # ========================================================

    def list_resources(self) -> list[dict]:
        # 通过 MCP 客户端获取所有资源的基本信息
        return self.client.list_resources()

    # ========================================================
    # 6. 读取指定资源
    # ========================================================

    def read_resource(
        self,
        uri: str,  # 资源唯一标识，例如 kb://refund-policy
    ) -> dict:

        # 根据 URI 获取 MCPResource 资源对象
        # 再使用 asdict() 将资源对象转换成字典
        return asdict(
            self.client.read_resource(uri)
        )

    # ========================================================
    # 7. 获取提示词模板列表
    # ========================================================

    def list_prompts(self) -> list[dict]:
        # 获取所有提示词模板的名称、描述和参数信息
        return self.client.list_prompts()

    # ========================================================
    # 8. 获取并填充指定提示词模板
    # ========================================================

    def get_prompt(
        self,
        name: str,        # 提示词模板名称
        arguments: dict,  # 用于替换模板占位符的参数
    ) -> str:

        # 通过客户端获取填充参数后的完整提示词
        # 返回值已经是字符串，无需使用 asdict() 转换
        return self.client.get_prompt(
            name=name,
            arguments=arguments,
        )

    # ========================================================
    # 9. 运行 MCP Host Agent
    # ========================================================

    def run_host_agent(
        self,
        user_request: str,  # 用户输入的自然语言请求
    ) -> dict:

        # 将用户请求交给 Host Agent 处理
        # Host 负责发现工具、选择工具、提取参数、
        # 调用工具以及生成最终回答
        result = self.host.run(user_request)

        # 将 MCPHostRunResult 数据类对象转换为字典
        # 包含用户请求、选择的工具、执行结果、最终回答和执行记录
        return asdict(result)


# 创建模块级服务实例，供其他模块直接导入和使用
# 避免每次调用时都重新创建 Server、Client 和 Host
mcp_intro_service = MCPIntroService()