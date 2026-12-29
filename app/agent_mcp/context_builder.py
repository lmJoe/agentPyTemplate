# 导入 MCP 相关的数据模型
from app.agent_mcp.schemas import (
    MCPToolExecutionResult,  # MCP 工具执行结果模型
    MCPToolSelection,        # MCP 工具选择结果模型
)


class AgentMCPContextBuilder:
    """
    Agent MCP 上下文构建器。

    主要负责两个功能：

    1. build_context()
       将用户请求、工具选择信息、工具执行结果
       组装成结构化的 Markdown 上下文文本，
       方便后续提供给大语言模型（LLM）使用。

    2. build_answer()
       根据用户意图和工具执行结果，
       生成用户可以直接阅读的自然语言回答。

    该类只负责数据整理和文本生成，
    不负责工具选择、工具调用以及审批操作。
    """

    def build_context(
        self,
        user_request: str,                           # 用户的原始请求
        selection: MCPToolSelection,                 # 工具选择结果
        tool_result: MCPToolExecutionResult | None,  # 工具执行结果，允许为空
    ) -> str:
        """
        构建 Agent MCP 上下文。

        将用户请求、工具选择结果、工具执行结果
        整理成 Markdown 格式的字符串。

        参数：
            user_request：用户输入的原始问题。
            selection：Agent 选择工具时产生的信息。
            tool_result：MCP 工具执行结果，未执行时可以为 None。

        返回：
            str：组装完成的上下文字符串。
        """

        # 使用列表保存每一行文本
        # 最后通过换行符拼接成完整的 Markdown 文档
        lines = [
            # Markdown 一级标题
            "# Agent MCP Context",

            # 空字符串用于生成空行，提高文本可读性
            "",

            # 保存用户的原始请求
            f"用户请求：{user_request}",

            "",

            # Markdown 二级标题
            "## 工具选择",

            # 用户意图，例如 query_order、refund_order
            # .value 用于获取枚举成员对应的实际值
            f"- intent：{selection.intent.value}",

            # Agent 选择的 MCP 工具名称
            f"- tool_name：{selection.tool_name}",

            # Agent 选择该工具的原因
            f"- reason：{selection.reason}",

            # 工具选择的置信度
            f"- confidence：{selection.confidence}",
        ]

        # 判断是否存在工具执行结果
        # 如果工具尚未执行，则跳过这部分内容
        if tool_result:

            # extend() 将列表中的多个元素逐个追加到 lines 中
            lines.extend([
                "",

                # 工具执行结果的二级标题
                "## 工具执行结果",

                # 实际执行的工具名称
                f"- tool_name：{tool_result.tool_name}",

                # 工具是否执行成功
                f"- success：{tool_result.success}",

                # 工具的风险等级
                f"- risk_level：{tool_result.risk_level}",

                # 工具调用是否已经得到确认
                f"- confirmed：{tool_result.confirmed}",

                "",

                # Markdown 三级标题，展示工具返回的业务数据
                "### result",

                # 将工具返回的数据转换为字符串
                # result 可能是字典、列表、字符串等类型
                str(tool_result.result),

                "",

                # Markdown 三级标题，展示错误信息
                "### error",

                # 如果没有错误信息，则使用空字符串
                # 避免直接显示 None
                str(tool_result.error_message or ""),
            ])

        # 使用换行符将列表中的所有字符串连接起来
        # 返回完整的 Markdown 格式上下文
        return "\n".join(lines)

    def build_answer(
        self,
        user_request: str,                           # 用户的原始请求
        selection: MCPToolSelection,                 # 工具选择结果
        tool_result: MCPToolExecutionResult | None,  # 工具执行结果
    ) -> str:
        """
        根据用户请求、工具选择结果以及工具执行结果，
        生成可以直接返回给用户的自然语言回答。

        主要处理以下情况：

        1. 不需要调用工具
        2. 已选择工具，但尚未执行
        3. 工具执行失败
        4. 查询订单
        5. 查询企业规则
        6. 查询客户信息
        7. 执行订单退款
        8. 其他工具执行成功的情况

        返回：
            str：最终生成的回答文本。
        """

        # ==================================================
        # 情况一：当前请求不需要调用 MCP 工具
        # ==================================================

        # 如果工具名称为空，说明当前没有选择工具
        if not selection.tool_name:

            # 返回提示信息，并展示用户的原始问题
            # 当前代码仅返回固定模板，没有实际调用大模型回答
            return (
                "这个问题不需要调用企业工具，我可以直接回答。"
                f"\n\n你刚才的问题是：{user_request}"
            )

        # ==================================================
        # 情况二：已经选择工具，但尚未执行
        # ==================================================

        # 例如高风险工具可能正在等待人工审批
        # 也可能是工具执行流程尚未开始
        if not tool_result:
            return (
                f"我已经判断这个问题需要调用 `{selection.tool_name}`，"
                "但当前还没有执行工具。"
            )

        # ==================================================
        # 情况三：MCP 工具执行失败
        # ==================================================

        # 根据 success 字段判断工具是否执行成功
        if not tool_result.success:

            # 返回工具名称以及具体的错误信息
            return (
                f"我尝试调用 MCP 工具 `{tool_result.tool_name}`，"
                f"但调用失败：{tool_result.error_message}"
            )

        # ==================================================
        # 情况四：查询订单
        # ==================================================

        # 判断用户意图是否为查询订单
        if selection.intent.value == "query_order":

            # 获取工具返回的订单数据
            # 此处假设 result 是一个字典
            data = tool_result.result

            # 将订单数据格式化为用户容易理解的文本
            return (
                # 获取订单编号
                f"我帮你查了一下订单 `{data.get('order_id')}`。\n\n"

                # 获取订单当前状态
                f"当前状态：{data.get('status')}\n"

                # 获取物流信息
                # 如果物流信息不存在、为 None 或为空字符串，
                # 则显示“暂无物流信息”
                f"物流信息：{data.get('logistics') or '暂无物流信息'}\n"

                # 获取订单金额，如果 amount 字段不存在则显示“未知”
                f"订单金额：{data.get('amount', '未知')}\n\n"

                # 告知用户数据来源
                "这个结果是通过 MCP 订单工具查询到的。"
            )

        # ==================================================
        # 情况五：查询企业规则
        # ==================================================

        # 判断用户意图是否为搜索企业政策或业务规则
        if selection.intent.value == "search_policy":

            # 将工具查询到的规则内容直接拼接到回答中
            return (
                "我查了一下企业规则，结果如下：\n\n"
                f"{tool_result.result}\n\n"
                "你可以基于这些规则再决定是否需要人工客服介入。"
            )

        # ==================================================
        # 情况六：查询客户信息
        # ==================================================

        # 判断用户意图是否为查询客户信息
        if selection.intent.value == "query_customer":

            # 获取工具返回的客户数据
            # 此处假设 result 是一个字典
            data = tool_result.result

            # 将客户数据格式化为自然语言文本
            return (
                # 获取客户手机号
                f"客户手机号：{data.get('mobile')}\n"

                # 获取客户等级
                f"客户等级：{data.get('level')}\n"

                # 获取客户标签列表
                # 使用逗号和空格将多个标签连接成字符串
                # 如果 tags 字段不存在，则使用空列表
                f"客户标签：{', '.join(data.get('tags', []))}\n"

                # 获取客户近期订单列表
                # 将多个订单编号拼接成一个字符串
                f"近期订单：{', '.join(data.get('recent_orders', []))}"
            )

        # ==================================================
        # 情况七：订单退款
        # ==================================================

        # 判断用户意图是否为订单退款
        if selection.intent.value == "refund_order":

            # 前面的代码已经判断工具执行成功
            # 此处负责展示退款工具的执行结果
            return (
                "退款工具已经执行完成。\n\n"
                f"执行结果：{tool_result.result}\n\n"
                "注意：生产环境中这类操作必须保留审批记录和审计日志。"
            )

        # ==================================================
        # 情况八：其他工具执行成功
        # ==================================================

        # 如果没有匹配到上述任何业务意图，
        # 则使用通用的工具执行成功回答模板
        # 方便后续扩展新的 MCP 工具
        return (
            f"MCP 工具 `{tool_result.tool_name}` 调用成功。\n\n"
            f"结果：{tool_result.result}"
        )