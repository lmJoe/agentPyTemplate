# 导入 MCP 客户端，用于与 MCP Server 进行交互
from app.mcp_intro.mcp_client import TeachingMCPClient

# 导入 Host 运行结果数据模型
from app.mcp_intro.schemas import MCPHostRunResult

# 整体执行流程
# 用户输入
#     │
#     ▼
# run()                     接收用户请求
#     │
#     ▼
# client.initialize()       获取服务器能力清单
#     │
#     ▼
# client.list_tools()       获取可用工具列表
#     │
#     ▼
# _select_tool()            选择 query_order 工具
#     │
#     ▼
# _extract_order_id()       提取订单号 12345
#     │
#     ▼
# _call_selected_tool()     通过 Client 调用 Server
#     │
#     ▼
# _build_answer()           根据工具结果生成回答
#     │
#     ▼
# MCPHostRunResult          返回最终回答和执行记录



class TeachingMCPHostAgent:
    """
    教学版 Host Agent。

    Host 负责：
    1. 接收用户请求。
    2. 通过 MCP Client 发现工具。
    3. 选择合适工具。
    4. 调用 MCP Server。
    5. 整合最终回答。
    """

    # 初始化 Host Agent
    def __init__(
        self,
        client: TeachingMCPClient,  # 接收外部传入的 MCP 客户端实例
    ):
        # 保存客户端实例，后续通过客户端调用服务器
        self.client = client

    # ========================================================
    # 1. Host Agent 的核心执行流程
    # ========================================================

    def run(
        self,
        user_request: str,  # 用户输入的请求
    ) -> MCPHostRunResult:

        # 创建列表，用于记录整个执行过程
        trace: list[str] = []

        # 第一步：初始化客户端，获取服务器能力清单
        manifest = self.client.initialize()

        # 从能力清单中获取服务器名称，并记录到执行日志
        trace.append(
            f"连接 MCP Server：{manifest['server']['name']}"
        )

        # 第二步：获取服务器提供的所有工具
        tools = self.client.list_tools()

        # 记录发现的工具数量
        trace.append(
            f"发现工具数量：{len(tools)}"
        )

        # 第三步：根据用户请求中的关键词选择合适的工具
        selected_tool = self._select_tool(user_request)

        # 记录选择的工具名称
        trace.append(
            f"选择工具：{selected_tool}"
        )

        # 如果没有匹配到合适的工具，则直接返回结果
        if not selected_tool:
            return MCPHostRunResult(
                user_request=user_request,  # 用户原始请求
                selected_tool=None,         # 没有选择工具
                tool_result=None,           # 没有工具执行结果
                final_answer="当前请求不需要调用 MCP 工具。",
                trace=trace,                # 执行过程记录
            )

        # 第四步：提取参数并调用选中的工具
        tool_result = self._call_selected_tool(
            selected_tool,
            user_request,
        )

        # 记录工具是否执行成功
        trace.append(
            f"工具调用结果：success={tool_result.success}"
        )

        # 第五步：根据用户请求和工具执行结果生成最终回答
        final_answer = self._build_answer(
            user_request=user_request,
            selected_tool=selected_tool,
            tool_result=tool_result,
        )

        # 第六步：将整个运行过程封装成统一的结果对象
        return MCPHostRunResult(
            user_request=user_request,    # 用户原始请求
            selected_tool=selected_tool,  # 选择的工具名称
            tool_result=tool_result,      # 工具执行结果
            final_answer=final_answer,    # 最终回答
            trace=trace,                  # 完整执行记录
        )

    # ========================================================
    # 2. 根据用户请求选择工具
    # ========================================================

    def _select_tool(
        self,
        user_request: str,
    ) -> str | None:

        # 教学示例中使用关键词匹配模拟大模型的工具选择
        # 按照代码顺序进行匹配，命中后立即返回

        # 如果用户请求中包含“订单”，选择订单查询工具
        if "订单" in user_request:
            return "query_order"

        # any() 表示只要有一个关键词匹配成功，就返回 True
        # 如果涉及退款、物流、售后或规则，则选择知识库检索工具
        if any(word in user_request for word in ["退款", "物流", "售后", "规则"]):
            return "search_knowledge_base"

        # 如果涉及客户、手机号或会员，则选择客户查询工具
        if any(word in user_request for word in ["客户", "手机号", "会员"]):
            return "query_customer"

        # 没有匹配到任何工具
        return None

    # ========================================================
    # 3. 根据选择的工具构建参数并执行调用
    # ========================================================

    def _call_selected_tool(
        self,
        selected_tool: str,  # 已选择的工具名称
        user_request: str,   # 用户原始请求
    ):

        # -------------------- 订单查询 --------------------
        if selected_tool == "query_order":

            # 从用户请求中提取订单编号
            order_id = self._extract_order_id(user_request)

            # 通过 MCP Client 调用订单查询工具
            return self.client.call_tool(
                name="query_order",
                arguments={
                    "order_id": order_id,  # 传入提取到的订单号
                },
            )

        # -------------------- 知识库检索 --------------------
        if selected_tool == "search_knowledge_base":

            # 将用户的完整问题作为知识库检索参数
            return self.client.call_tool(
                name="search_knowledge_base",
                arguments={
                    "query": user_request,
                },
            )

        # -------------------- 客户信息查询 --------------------
        if selected_tool == "query_customer":

            # 调用客户查询工具
            # 教学示例使用固定手机号，暂未从用户请求中提取
            return self.client.call_tool(
                name="query_customer",
                arguments={
                    "mobile": "13800000000",
                },
            )

        # 兜底处理：如果是其他工具，则尝试使用空参数调用
        return self.client.call_tool(
            name=selected_tool,
            arguments={},
        )

    # ========================================================
    # 4. 从用户请求中提取订单编号
    # ========================================================

    def _extract_order_id(
        self,
        text: str,
    ) -> str:

        # 遍历字符串中的每一个字符
        # isdigit() 判断当前字符是否为数字
        # "".join() 将所有数字字符拼接成一个字符串
        #
        # 例如输入："帮我查询订单12345的物流信息"
        # 提取结果："12345"
        digits = "".join(
            char for char in text
            if char.isdigit()
        )

        # 如果成功提取到数字，则返回提取结果
        # 如果没有提取到数字，则使用默认订单号 "10001"
        return digits or "10001"

    # ========================================================
    # 5. 根据工具执行结果生成最终回答
    # ========================================================

    def _build_answer(
        self,
        user_request: str,   # 用户原始请求
        selected_tool: str,  # 调用的工具名称
        tool_result,         # 工具执行结果对象
    ) -> str:

        # 如果工具执行失败，则返回工具名称和具体错误信息
        if not tool_result.success:
            return (
                f"我尝试通过 MCP 工具 {selected_tool} 处理你的问题，"
                f"但调用失败：{tool_result.error_message}"
            )

        # 如果工具执行成功，则将用户问题和工具结果拼接成最终回答
        # 这里使用字符串拼接模拟回答生成过程
        return (
            f"我已经通过 MCP 工具 `{selected_tool}` 查询到结果。\n\n"
            f"用户问题：{user_request}\n\n"
            f"工具结果：{tool_result.result}\n\n"
            "这个过程体现了 MCP 的价值：Host 不直接耦合企业系统，"
            "而是通过 MCP Client 调用 MCP Server 暴露的标准工具。"
        )