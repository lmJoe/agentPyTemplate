import operator  # 提供列表拼接等运算符；下面用 operator.add 合并状态更新
from typing import Annotated, Literal, TypedDict

from langchain_core.messages import AnyMessage, HumanMessage
from langgraph.graph.message import add_messages


# 定义了一个 LangGraph 多 Agent 工作流的共享状态结构，并提供函数来创建工作流的初始状态。
# - AgentTraceItem 和 WorkerResult：约定 Agent 执行记录及其结果的数据结构。
# - MultiAgentState：定义工作流节点之间共享的数据，例如任务类型、执行计划、各 Agent 的结果、日志和重试次数。
# - Annotated[..., add_messages]：让 LangGraph 按消息列表的规则合并消息状态。
# - Annotated[..., operator.add]：让计划、轨迹、日志和错误等列表在节点更新时追加合并。
# - create_initial_multi_agent_state(...)：接收用户问题，创建状态字典，并把其他字段初始化为默认值。



# 单条 Agent 执行轨迹。total=False 表示这些字段都是可选的。
class AgentTraceItem(TypedDict, total=False):
    agent_name: str              # 执行本次操作的 Agent 名称
    input_summary: str           # Agent 收到的输入摘要
    output_summary: str          # Agent 返回结果的摘要
    next_agent: str | None       # 接下来准备交给哪个 Agent；None 表示暂无后续 Agent
    reason: str                  # 调度或执行原因


# Worker Agent 的统一结果结构。total=False 表示结果字段可以按需提供。
class WorkerResult(TypedDict, total=False):
    agent_name: str              # 执行任务的 Agent 名称
    success: bool                # 任务是否成功
    content: str                 # 面向文本的结果内容
    data: dict                   # 结构化结果数据
    confidence: float            # 结果置信度，通常在 0 到 1 之间


# 多 Agent 工作流的共享状态定义。
class MultiAgentState(TypedDict):
    user_question: str            # 用户最初提出的问题

    # 消息列表使用 add_messages 作为 reducer：
    # LangGraph 更新状态时会追加消息，并按消息 ID 处理更新。
    messages: Annotated[list[AnyMessage], add_messages]

    # 任务类别只能是以下值之一，用于选择合适的处理流程。
    task_type: Literal[
        "general",
        "ecommerce",
        "data_analysis",
        "research",
        "unknown",
    ]

    # 用 operator.add 合并不同节点返回的 plan 列表。
    plan: Annotated[list[str], operator.add]

    current_agent: str | None     # 当前正在执行的 Agent
    next_agent: str | None        # 调度器计划执行的下一个 Agent
    active_agent: str | None      # 当前处于活动状态的 Agent

    # 各类 Agent 的执行结果；没有结果时为 None。
    order_result: WorkerResult | None       # 订单查询结果
    refund_result: WorkerResult | None      # 退款处理结果
    rag_result: WorkerResult | None         # 检索增强生成（RAG）结果
    sql_result: WorkerResult | None         # SQL 查询结果
    analysis_result: WorkerResult | None    # 数据分析结果
    chart_result: WorkerResult | None       # 图表生成结果
    report_result: WorkerResult | None      # 报告生成结果
    review_result: WorkerResult | None      # 结果审核结果

    final_answer: str             # 最终返回给用户的答案
    is_finished: bool             # 工作流是否已完成

    retry_count: int              # 当前已重试次数
    max_retry: int                # 允许的最大重试次数

    # 这些列表使用 operator.add 合并各节点新增的内容。
    agent_trace: Annotated[list[AgentTraceItem], operator.add]  # Agent 执行轨迹
    logs: Annotated[list[str], operator.add]                    # 普通运行日志
    errors: Annotated[list[str], operator.add]                  # 错误信息


def create_initial_multi_agent_state(
    user_question: str,
) -> MultiAgentState:
    """根据用户问题创建多 Agent 工作流的初始状态。"""
    return {
        "user_question": user_question,

        # 将用户问题放入消息历史，作为对话的第一条消息。
        "messages": [
            HumanMessage(content=user_question)
        ],

        # 初始阶段尚未分类任务。
        "task_type": "unknown",

        # 尚未生成执行计划。
        "plan": [],

        # 尚未开始调度 Agent。
        "current_agent": None,
        "next_agent": None,
        "active_agent": None,

        # 各处理节点尚无执行结果。
        "order_result": None,
        "refund_result": None,
        "rag_result": None,
        "sql_result": None,
        "analysis_result": None,
        "chart_result": None,
        "report_result": None,
        "review_result": None,

        # 工作流尚未完成，也还没有最终答案。
        "final_answer": "",
        "is_finished": False,

        # 重试计数从 0 开始，最多允许重试 2 次。
        "retry_count": 0,
        "max_retry": 2,

        # 运行轨迹、日志和错误记录初始为空。
        "agent_trace": [],
        "logs": [],
        "errors": [],
    }