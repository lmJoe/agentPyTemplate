# 导入 MCP 审批管理器的全局实例
# 负责创建、查询、通过和拒绝审批请求
from app.agent_mcp.approval import mcp_approval_store

# 导入 MCP 上下文构建器
# 负责构建大模型上下文以及生成用户回答
from app.agent_mcp.context_builder import AgentMCPContextBuilder

# 导入本地企业 MCP 客户端
# 负责发现可用工具以及调用具体的 MCP 工具
from app.agent_mcp.mcp_client import LocalEnterpriseMCPClient

# 导入 Agent MCP 相关的数据模型
from app.agent_mcp.schemas import (
    AgentMCPRunRequest,       # Agent 运行请求模型
    AgentMCPRunResult,        # Agent 运行结果模型
    AgentMCPStatus,           # Agent 运行状态枚举
    MCPToolExecutionResult,   # MCP 工具执行结果模型（当前代码未直接使用）
)

# 导入 MCP 工具路由器
# 负责根据用户请求识别用户意图并选择合适的工具
from app.agent_mcp.tool_router import AgentMCPToolRouter


# 完整链路：
# 1. list_tools
# 2. route
# 3. 判断是否高风险
# 4. 等待人工确认
# 5. call_tool
# 6. build_context
# 7. build_answer
# 8. 返回 trace


class AgentWithMCP:
    """
    集成 MCP 工具调用能力的 AI Agent。

    该类是整个 Agent MCP 模块的核心流程调度器，
    负责协调各个组件完成一次完整的用户请求处理。

    主要职责：

    1. 接收用户请求
    2. 根据用户角色发现可用的 MCP 工具
    3. 分析用户意图并选择工具
    4. 判断工具是否需要人工审批
    5. 创建或处理审批请求
    6. 调用 MCP 工具
    7. 构建 Agent 上下文
    8. 生成最终回答
    9. 记录整个执行过程
    10. 返回统一的执行结果
    """

    def __init__(self):
        """
        初始化 Agent 所依赖的核心组件。
        """

        # 初始化 MCP 客户端
        # 负责工具发现（list_tools）和工具调用（call_tool）
        self.client = LocalEnterpriseMCPClient()

        # 初始化 MCP 工具路由器
        # 负责识别用户意图、选择工具以及提取调用参数
        self.router = AgentMCPToolRouter()

        # 初始化上下文构建器
        # 负责整理工具执行信息以及生成最终回答
        self.context_builder = AgentMCPContextBuilder()

    def run(
        self,
        request: AgentMCPRunRequest,
    ) -> AgentMCPRunResult:
        """
        执行一次完整的 Agent MCP 请求处理流程。

        参数：
            request：Agent 运行请求对象，包含用户请求、
                     用户角色、用户 ID、租户 ID、审批 ID 等信息。

        返回：
            AgentMCPRunResult：统一的 Agent 运行结果，
                               包含运行状态、用户意图、工具选择结果、
                               工具执行结果、最终回答、上下文和执行轨迹。
        """

        # ==================================================
        # 第一步：初始化执行轨迹
        # ==================================================

        # 创建一个字符串列表，用于记录本次 Agent 的执行过程
        # 可以用于调试、问题排查以及前端流程展示
        trace: list[str] = []

        # 记录用户发送的原始请求
        trace.append(
            f"收到用户请求：{request.user_request}"
        )

        # ==================================================
        # 第二步：发现当前用户可使用的 MCP 工具
        # ==================================================

        # 将当前用户角色传入 MCP 客户端
        # 由客户端负责返回该角色对应的工具列表
        # 不同角色可能拥有不同的工具访问权限
        tools = self.client.list_tools(
            role=request.role
        )

        # 记录本次发现的工具数量
        trace.append(
            f"通过 MCP Client 发现工具数量：{len(tools)}"
        )

        # ==================================================
        # 第三步：分析用户意图并选择 MCP 工具
        # ==================================================

        # 将用户请求和可用工具列表传给工具路由器
        # 由路由器判断：
        # 1. 用户想要做什么
        # 2. 是否需要调用工具
        # 3. 应该调用哪个工具
        # 4. 调用工具需要哪些参数
        selection = self.router.route(
            user_request=request.user_request,
            tools=tools,
        )

        # 记录工具路由结果
        # intent.value：用户意图的枚举值
        # tool_name：最终选择的工具名称
        trace.append(
            f"工具路由结果：intent={selection.intent.value}, tool={selection.tool_name}"
        )

        # ==================================================
        # 第四步：判断是否需要调用 MCP 工具
        # ==================================================

        # 如果路由器没有选择工具，则进入无工具处理流程
        if not selection.tool_name:

            # 调用上下文构建器生成回答
            # 由于没有执行工具，因此 tool_result 为 None
            final_answer = self.context_builder.build_answer(
                user_request=request.user_request,
                selection=selection,
                tool_result=None,
            )

            # 直接返回运行结果，结束本次 Agent 执行
            # 后续审批、工具调用等流程不会继续执行
            return AgentMCPRunResult(
                # 当前运行状态：不需要调用工具
                status=AgentMCPStatus.NO_TOOL_NEEDED,

                # 用户原始请求
                user_request=request.user_request,

                # 路由器识别出来的用户意图
                intent=selection.intent,

                # 保存完整的工具选择结果
                selected_tool=selection,

                # 没有执行工具，因此工具结果为空
                tool_result=None,

                # 返回生成的回答
                final_answer=final_answer,

                # 不需要审批
                approval_request=None,

                # 当前分支没有构建 MCP 上下文
                context=None,

                # 返回执行轨迹
                trace=trace,
            )

        # ==================================================
        # 第五步：查找被选中工具的详细信息
        # ==================================================

        # 根据工具名称，从之前发现的工具列表中查找对应工具
        # 获取工具的风险等级等元数据信息
        discovered_tool = self._find_tool(
            tools=tools,
            tool_name=selection.tool_name,
        )

        # ==================================================
        # 第六步：判断工具是否属于高风险工具
        # ==================================================

        # 同时满足以下条件时，进入高风险审批流程：
        # 1. 找到了对应的工具
        # 2. 工具风险等级为 high
        #
        # 注意：如果没有找到工具，当前代码会跳过审批判断，
        #       后续仍然会尝试调用工具
        if discovered_tool and discovered_tool.risk_level == "high":

            # --------------------------------------------------
            # 情况一：当前请求没有携带审批 ID
            # --------------------------------------------------

            # 首次调用高风险工具时通常没有审批 ID
            # 因此需要先创建一个审批请求
            if not request.confirmed_approval_id:

                # 调用审批管理器创建审批记录
                approval = mcp_approval_store.create_approval(
                    # 发起操作的用户 ID
                    user_id=request.user_id,

                    # 用户所属的租户 ID
                    tenant_id=request.tenant_id,

                    # 需要审批的工具名称
                    tool_name=selection.tool_name,

                    # 工具执行时需要使用的参数
                    arguments=selection.arguments,

                    # 工具选择原因，作为本次审批的原因
                    reason=selection.reason,

                    # 当前工具的风险等级
                    risk_level=discovered_tool.risk_level,
                )

                # 记录审批请求 ID
                trace.append(
                    f"高风险工具需要人工确认：{approval.approval_id}"
                )

                # 返回等待审批状态
                # 通过 return 提前结束本次请求
                # 此时不会真正执行高风险 MCP 工具
                return AgentMCPRunResult(
                    # 当前运行状态：等待人工审批
                    status=AgentMCPStatus.WAITING_APPROVAL,

                    # 用户原始请求
                    user_request=request.user_request,

                    # 用户意图
                    intent=selection.intent,

                    # 工具选择结果
                    selected_tool=selection,

                    # 工具尚未执行
                    tool_result=None,

                    # 提示用户需要人工确认
                    final_answer=(
                        "这个操作属于高风险 MCP 工具调用，需要人工确认后才能执行。"
                    ),

                    # 将审批请求对象返回给调用方
                    # 调用方可以从中获取 approval_id
                    approval_request=approval,

                    # 当前尚未构建工具执行上下文
                    context=None,

                    # 返回本次运行的执行轨迹
                    trace=trace,
                )

            # --------------------------------------------------
            # 情况二：当前请求已经携带审批 ID
            # --------------------------------------------------

            # 根据审批 ID 调用审批管理器的 approve() 方法
            # 将对应审批记录的状态修改为 approved
            #
            # 注意：根据前面的 MCPApprovalStore 实现，
            # 这里会主动将审批设置为通过，
            # 并没有验证独立的人工审批是否已经完成
            approval = mcp_approval_store.approve(
                request.confirmed_approval_id
            )

            # 判断审批记录中的工具名称
            # 是否与当前准备调用的工具名称一致
            if approval.tool_name != selection.tool_name:

                # 如果不一致，则抛出异常，终止后续执行
                # 注意：此时原审批记录已经被修改为 approved
                raise ValueError(
                    "确认的 approval 与当前工具不匹配。"
                )

            # 记录高风险工具确认信息
            trace.append(
                f"已确认高风险工具：{approval.approval_id}"
            )

        # ==================================================
        # 第七步：调用 MCP 工具
        # ==================================================

        # 执行路由器选择的 MCP 工具
        tool_result = self.client.call_tool(
            # 需要调用的工具名称
            tool_name=selection.tool_name,

            # 本次路由器提取的工具调用参数
            arguments=selection.arguments,

            # 当前用户角色，供客户端进行权限判断
            role=request.role,

            # 当前用户 ID
            user_id=request.user_id,

            # 当前用户所属租户 ID
            tenant_id=request.tenant_id,

            # 将审批 ID 转换为布尔值
            # 有非空审批 ID 时为 True
            # 没有审批 ID 时为 False
            # 该值本身不能证明审批记录有效
            confirmed=bool(request.confirmed_approval_id),
        )

        # 记录工具执行是否成功
        trace.append(
            f"MCP 工具调用完成：success={tool_result.success}"
        )

        # ==================================================
        # 第八步：构建 Agent MCP 上下文
        # ==================================================

        # 将用户请求、工具选择结果、工具执行结果
        # 整理为结构化的 Markdown 上下文
        # 后续可以提供给大语言模型使用
        context = self.context_builder.build_context(
            user_request=request.user_request,
            selection=selection,
            tool_result=tool_result,
        )

        # ==================================================
        # 第九步：生成最终回答
        # ==================================================

        # 根据用户意图和工具执行结果，
        # 使用预定义的回答模板生成自然语言回答
        final_answer = self.context_builder.build_answer(
            user_request=request.user_request,
            selection=selection,
            tool_result=tool_result,
        )

        # ==================================================
        # 第十步：封装并返回最终执行结果
        # ==================================================

        return AgentMCPRunResult(
            # 使用三元表达式判断最终运行状态
            # 工具执行成功则返回 SUCCESS
            # 工具执行失败则返回 FAILED
            status=(
                AgentMCPStatus.SUCCESS
                if tool_result.success
                else AgentMCPStatus.FAILED
            ),

            # 用户原始请求
            user_request=request.user_request,

            # 识别到的用户意图
            intent=selection.intent,

            # 完整的工具选择信息
            selected_tool=selection,

            # MCP 工具实际执行结果
            tool_result=tool_result,

            # 最终返回给用户的自然语言回答
            final_answer=final_answer,

            # 当前分支不返回审批请求对象
            approval_request=None,

            # 构建完成的 MCP 上下文
            context=context,

            # 本次 Agent 的完整执行轨迹
            trace=trace,
        )

    def _find_tool(
        self,
        tools,
        tool_name: str,
    ):
        """
        根据工具名称，从工具列表中查找对应的工具。

        这是一个内部辅助方法，主要用于获取工具的详细信息，
        例如工具名称、描述、风险等级等。

        参数：
            tools：MCP 客户端发现的工具列表。
            tool_name：需要查找的工具名称。

        返回：
            找到时返回对应的工具对象。
            未找到时返回 None。
        """

        # 遍历所有可用工具
        for tool in tools:

            # 判断当前工具名称是否与目标工具名称一致
            if tool.name == tool_name:

                # 找到对应的工具后立即返回
                return tool

        # 遍历完成后仍未找到对应工具
        return None