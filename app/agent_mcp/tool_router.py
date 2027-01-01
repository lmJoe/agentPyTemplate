# 从 Agent MCP 数据模型模块中导入相关数据类和枚举
from app.agent_mcp.schemas import (
    AgentMCPIntent,     # 用户意图枚举，例如查询订单、申请退款
    MCPDiscoveredTool,  # MCP 工具信息模型，描述当前可用的工具
    MCPToolSelection,   # 工具选择结果模型，封装路由决策结果
)

# 根据用户问题和 MCP 工具列表，选择合适工具。

class AgentMCPToolRouter:
    """
    教学版 Agent MCP 工具路由器。

    主要职责：
    1. 接收用户输入的自然语言请求。
    2. 获取当前可用的 MCP 工具名称。
    3. 根据关键词和条件判断识别用户意图。
    4. 根据用户意图选择对应的 MCP 工具。
    5. 从用户请求中提取工具调用参数。
    6. 返回标准化的工具选择结果。
    7. 对于无需调用工具的问题，返回普通聊天意图。

    当前版本采用基于规则的路由方式（Rule-based Routing），
    通过 if 条件、关键词匹配和简单的字符串处理完成工具选择。

    生产环境可以替换为以下方案：

    1. LLM Structured Output Router
       使用大语言模型理解用户请求，并输出结构化工具选择结果。

    2. Embedding Similarity Tool Router
       使用向量嵌入模型计算用户请求与工具描述之间的语义相似度，
       选择语义最匹配的工具。

    3. Rule + LLM 混合路由
       使用规则处理明确、固定的业务场景，
       使用大语言模型处理复杂或模糊的用户请求。

    注意：
        当前类只负责工具选择，不负责实际执行工具，
        也不负责最终的权限校验、风险审批和业务操作。
    """

    def route(
        self,
        user_request: str,
        tools: list[MCPDiscoveredTool],
    ) -> MCPToolSelection:
        """
        根据用户请求和当前可用工具列表进行工具路由。

        参数：
            user_request:
                用户输入的自然语言请求。
                例如：
                "帮我查询订单10001"
                "帮我申请订单10001退款"
                "你们的退款规则是什么？"

            tools:
                当前可用的 MCP 工具对象列表。
                通常由 LocalEnterpriseMCPClient.list_tools() 获取。

        返回：
            MCPToolSelection:
                标准化的工具选择结果，包含以下信息：

                intent：识别出的用户意图
                tool_name：选择的工具名称
                arguments：工具调用参数
                reason：选择该工具的原因
                confidence：预设的置信度

        当前路由优先级：
            1. 订单退款
            2. 订单查询
            3. 企业政策搜索
            4. 客户信息查询
            5. 普通聊天

        由于每个匹配分支都会直接 return，
        因此优先匹配成功的规则会决定最终路由结果。
        """

        # =====================================================
        # 第一步：提取所有可用工具的名称
        # =====================================================

        # 使用集合推导式，从工具对象列表中提取工具名称
        #
        # 假设 tools 中包含以下几个工具：
        # [
        #     MCPDiscoveredTool(name="query_order_status", ...),
        #     MCPDiscoveredTool(name="refund_order", ...),
        #     MCPDiscoveredTool(name="query_customer_profile", ...)
        # ]
        #
        # 转换后得到一个集合：
        # {
        #     "query_order_status",
        #     "refund_order",
        #     "query_customer_profile"
        # }
        #
        # 使用 set 的好处：
        # 1. 自动去除重复名称。
        # 2. 方便快速判断某个工具是否存在。
        # 3. 平均情况下，成员查找的时间复杂度为 O(1)。
        tool_names = {
            tool.name
            for tool in tools
        }

        # =====================================================
        # 第二步：判断用户是否希望发起订单退款
        # =====================================================

        # 必须同时满足以下两个条件：
        #
        # 条件一：用户请求中包含“退款”
        #
        # 条件二：用户请求中至少包含以下一个关键词：
        #         “发起”、“申请”、“帮我退”
        #
        # 可能匹配的用户请求：
        # "帮我申请订单10001退款"
        # "我要发起退款"
        # "帮我退款"
        #
        # 这里将退款操作放在订单查询之前，
        # 避免包含订单编号的退款请求优先匹配订单查询规则。
        if "退款" in user_request and any(
            word in user_request
            for word in ["发起", "申请", "帮我退"]
        ):

            # 创建并返回退款工具选择结果
            return MCPToolSelection(

                # 用户意图：订单退款
                intent=AgentMCPIntent.REFUND_ORDER,

                # 判断当前可用工具列表中是否存在退款工具
                #
                # 如果存在，则选择 refund_order
                # 如果不存在，则返回 None
                tool_name=(
                    "refund_order"
                    if "refund_order" in tool_names
                    else None
                ),

                # 构造退款工具所需要的调用参数
                arguments={

                    # 从用户请求中提取订单编号
                    # 例如："申请订单10001退款" -> "10001"
                    "order_id": self._extract_order_id(user_request),

                    # 设置默认退款原因
                    # 当前教学版本使用固定字符串
                    "reason": "用户申请退款",
                },

                # 当前工具选择的原因
                # 退款会修改业务数据，因此属于写操作
                reason="用户请求发起退款，属于写操作。",

                # 预设的工具选择置信度
                # 当前是人工设置的固定值
                confidence=0.92,
            )

        # =====================================================
        # 第三步：判断用户是否希望查询订单状态
        # =====================================================

        # 必须同时满足以下两个条件：
        #
        # 条件一：用户请求中包含“订单”
        #
        # 条件二：用户请求中至少存在一个数字字符
        #
        # 可能匹配的用户请求：
        # "帮我查询订单10001"
        # "订单10002发货了吗？"
        # "我的订单10003现在是什么状态？"
        #
        # char.isdigit() 用于判断字符是否为数字。
        if "订单" in user_request and any(
            char.isdigit()
            for char in user_request
        ):

            # 创建并返回订单查询工具选择结果
            return MCPToolSelection(

                # 用户意图：查询订单
                intent=AgentMCPIntent.QUERY_ORDER,

                # 如果订单查询工具存在，则选择该工具
                # 否则返回 None
                tool_name=(
                    "query_order_status"
                    if "query_order_status" in tool_names
                    else None
                ),

                # 构造订单查询工具参数
                arguments={

                    # 提取用户请求中的订单编号
                    "order_id": self._extract_order_id(user_request),
                },

                # 记录工具选择原因
                reason="用户询问订单状态，需要调用订单查询工具。",

                # 人工预设的置信度
                confidence=0.9,
            )

        # =====================================================
        # 第四步：判断用户是否希望查询企业政策或业务规则
        # =====================================================

        # 只要用户请求中包含以下任意一个关键词，
        # 就认为用户可能在询问企业政策或业务规则。
        #
        # 关键词：
        # “退款”、“物流”、“售后”、“规则”、“可以退”
        #
        # 可能匹配的用户请求：
        # "你们的退款规则是什么？"
        # "物流一般需要多长时间？"
        # "商品可以退吗？"
        # "售后服务有哪些？"
        if any(
            word in user_request
            for word in ["退款", "物流", "售后", "规则", "可以退"]
        ):

            # 创建并返回企业政策搜索工具选择结果
            return MCPToolSelection(

                # 用户意图：搜索企业政策
                intent=AgentMCPIntent.SEARCH_POLICY,

                # 判断当前是否存在企业政策搜索工具
                tool_name=(
                    "search_enterprise_policy"
                    if "search_enterprise_policy" in tool_names
                    else None
                ),

                # 将用户的完整问题作为搜索参数
                arguments={
                    "query": user_request,
                },

                # 记录工具选择原因
                reason="用户询问规则类问题，需要检索企业政策。",

                # 人工预设的置信度
                confidence=0.88,
            )

        # =====================================================
        # 第五步：判断用户是否希望查询客户信息
        # =====================================================

        # 当用户请求中包含以下任意一个关键词时，
        # 认为用户可能需要查询 CRM 系统中的客户资料。
        #
        # CRM：Customer Relationship Management
        # 即客户关系管理系统。
        #
        # 可能匹配的用户请求：
        # "查询客户13800000000的信息"
        # "查询手机号13800000000的会员等级"
        # "这个客户是不是VIP？"
        if any(
            word in user_request
            for word in ["客户", "手机号", "会员", "VIP"]
        ):

            # 创建并返回客户信息查询工具选择结果
            return MCPToolSelection(

                # 用户意图：查询客户
                intent=AgentMCPIntent.QUERY_CUSTOMER,

                # 判断当前是否存在客户信息查询工具
                tool_name=(
                    "query_customer_profile"
                    if "query_customer_profile" in tool_names
                    else None
                ),

                # 构造客户查询工具参数
                arguments={

                    # 从用户请求中提取手机号码
                    "mobile": self._extract_mobile(user_request),
                },

                # 记录工具选择原因
                reason="用户询问客户信息，需要调用 CRM 工具。",

                # 人工预设的置信度
                confidence=0.86,
            )

        # =====================================================
        # 第六步：默认处理，普通聊天
        # =====================================================

        # 如果以上所有规则都没有匹配成功，
        # 则将当前用户请求归类为普通聊天。
        #
        # 例如：
        # "你好"
        # "你是谁？"
        # "谢谢你"
        #
        # 注意：未匹配规则的业务请求也可能进入这里。
        return MCPToolSelection(

            # 用户意图：普通聊天
            intent=AgentMCPIntent.GENERAL_CHAT,

            # 不选择任何 MCP 工具
            tool_name=None,

            # 不需要工具调用参数
            arguments={},

            # 记录路由原因
            reason="当前问题不需要调用 MCP 工具。",

            # 默认分支的预设置信度
            confidence=0.6,
        )

    def _extract_order_id(
        self,
        text: str,
    ) -> str:
        """
        从用户输入的文本中提取订单编号。

        参数：
            text:
                用户输入的自然语言文本。
                例如 "帮我查询订单10001"。

        返回：
            str:
                提取到的数字字符串。

        提取逻辑：
            1. 遍历文本中的每一个字符。
            2. 判断当前字符是否为数字。
            3. 保留所有数字字符。
            4. 将所有数字拼接成一个字符串。
            5. 如果没有提取到数字，则返回默认订单号 "10001"。

        注意：
            当前教学版本会拼接文本中的全部数字，
            无法区分订单号、手机号、日期和金额。

            默认订单号仅适用于演示，
            实际业务中应提示用户补充订单编号。
        """

        # 遍历文本中的每一个字符
        # 使用 isdigit() 判断字符是否为数字
        # 使用 join() 将所有数字拼接成字符串
        #
        # 例如：
        # text = "帮我查询订单10001"
        # digits = "10001"
        digits = "".join(
            char for char in text
            if char.isdigit()
        )

        # 如果 digits 不为空，则返回提取出的数字字符串
        # 如果 digits 为空字符串，则返回默认订单号 "10001"
        return digits or "10001"

    def _extract_mobile(
        self,
        text: str,
    ) -> str:
        """
        从用户输入的文本中提取手机号码。

        参数：
            text:
                用户输入的自然语言文本。
                例如 "帮我查询手机号13800000000的客户信息"。

        返回：
            str:
                提取到的11位数字字符串。

        提取逻辑：
            1. 提取文本中的所有数字字符。
            2. 判断数字字符串长度是否大于或等于11。
            3. 如果满足条件，返回前11位数字。
            4. 如果不足11位，则返回默认手机号。

        注意：
            当前代码只判断数字长度，没有验证号码格式，
            也没有判断这些数字是否属于同一个手机号。

            默认手机号只适用于教学演示，
            实际业务中应要求用户提供正确的手机号。
        """

        # 提取文本中的所有数字字符
        # 并将这些数字拼接成一个字符串
        digits = "".join(
            char for char in text
            if char.isdigit()
        )

        # 判断提取出来的数字是否至少有11位
        if len(digits) >= 11:

            # 使用字符串切片，取前11位数字作为手机号
            return digits[:11]

        # 如果数字不足11位，则使用教学版默认手机号
        return "13800000000"