import operator
from dataclasses import dataclass
from typing import Annotated, Literal, TypedDict

from langchain_core.messages import AnyMessage, HumanMessage
from langgraph.graph.message import add_messages


# 订单信息。total=False 表示所有字段都是可选的，
# 因此一个订单可以只包含当前已查询到的字段。
class OrderInfo(TypedDict, total=False):
    order_id: str
    status: str
    status_text: str
    amount: float
    currency: str
    tracking_company: str | None
    tracking_no: str | None
    latest_event: str | None


# 检索到的知识库来源信息，例如文档、文本块及相关度。
class SourceInfo(TypedDict, total=False):
    document_id: str
    chunk_id: str
    source: str
    content_preview: str
    score: float


# 智能体执行过程中的单条追踪记录。
class AgentTraceItem(TypedDict, total=False):
    node_name: str
    input_summary: str
    output_summary: str
    route_to: str | None
    reason: str


# 用户记忆条目，可用于保存偏好、资料或行为等信息。
class UserMemoryItem(TypedDict, total=False):
    key: str
    type: Literal["preference", "profile", "behavior", "note"]
    content: str
    confidence: float
    source: str


# 人工审核或确认的结果。
class HumanDecision(TypedDict, total=False):
    type: Literal["approve", "reject", "edit"]
    reviewer_id: str
    reason: str | None
    edited_payload: dict | None


# LangGraph 节点之间共享的主要状态。
class EcommerceAgentState(TypedDict):
    # 用户当前提出的问题，以及对话消息列表。
    user_question: str
    messages: Annotated[list[AnyMessage], add_messages]

    # 意图识别结果。
    intent: Literal[
        "general",
        "query_order",
        "logistics",
        "refund",
        "after_sales",
        "human_service",
        "remember_preference",
        "unknown",
    ]

    # 订单查询相关信息。
    order_id: str | None
    order_info: OrderInfo | None

    # 政策或知识库检索相关信息。
    policy_query: str | None
    policy_answer: str | None

    # operator.add 表示更新状态时，将新来源追加到已有列表。
    sources: Annotated[list[SourceInfo], operator.add]
    rag_hit: bool

    # 风险判断和人工确认相关字段。
    risk_level: Literal["low", "medium", "high"]
    need_human_confirm: bool
    pending_action: str | None
    pending_payload: dict | None
    human_decision: HumanDecision | None
    action_result: dict | None

    # 用户记忆。新结果会追加到已有列表。
    recalled_memories: Annotated[list[UserMemoryItem], operator.add]
    new_memories: Annotated[list[UserMemoryItem], operator.add]

    # 回复生成和流程完成状态。
    draft_answer: str
    final_answer: str
    is_finished: bool

    # 重试控制。
    retry_count: int
    max_retry: int

    # 执行轨迹、普通日志和错误信息。
    # operator.add 让节点返回的新列表元素追加到原列表。
    agent_trace: Annotated[list[AgentTraceItem], operator.add]
    logs: Annotated[list[str], operator.add]
    errors: Annotated[list[str], operator.add]


# 运行期上下文，存放租户和会话等信息。
# 与状态中的流程数据分开，通常不会作为节点更新结果的一部分。
@dataclass
class EcommerceAgentContext:
    tenant_id: str
    user_id: str
    conversation_id: str


def create_initial_state(
    user_question: str,
) -> EcommerceAgentState:
    """为一轮新的对话创建初始状态。"""
    return {
        "user_question": user_question,

        # 初始化消息列表，并加入用户的第一条消息。
        "messages": [
            HumanMessage(content=user_question)
        ],

        # 尚未识别意图。
        "intent": "unknown",

        # 订单信息尚未查询。
        "order_id": None,
        "order_info": None,

        # 尚未进行政策检索。
        "policy_query": None,
        "policy_answer": None,
        "sources": [],
        "rag_hit": False,

        # 默认风险较低，暂时不需要人工确认。
        "risk_level": "low",
        "need_human_confirm": False,
        "pending_action": None,
        "pending_payload": None,
        "human_decision": None,
        "action_result": None,

        # 尚无已召回或新建的用户记忆。
        "recalled_memories": [],
        "new_memories": [],

        # 尚未生成回答，流程尚未结束。
        "draft_answer": "",
        "final_answer": "",
        "is_finished": False,

        # 初始重试次数为 0，最多重试 2 次。
        "retry_count": 0,
        "max_retry": 2,

        # 初始化追踪、日志和错误列表。
        "agent_trace": [],
        "logs": [],
        "errors": [],
    }


def append_user_message(
    user_question: str,
) -> dict:
    """构造一次状态更新，把新的用户消息加入当前对话。"""
    return {
        "user_question": user_question,

        # LangGraph 的 add_messages 会把新消息合并到已有消息中。
        "messages": [
            HumanMessage(content=user_question)
        ],
    }