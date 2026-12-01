import operator
from dataclasses import dataclass
from typing import Annotated, Literal, TypedDict

from langchain_core.messages import AnyMessage, HumanMessage
from langgraph.graph.message import add_messages

# 定义了一个用于用户记忆处理工作流的数据结构和初始化函数，适合在 LangGraph 中作为共享状态使用。
# - UserMemoryItem 描述一条记忆可以包含哪些信息，例如偏好、个人资料、行为或备注。
# - MemoryState 描述工作流运行过程中共享的数据，包括用户问题、消息记录、检索到的记忆、新记忆、意图、答复和日志等。
# - Annotated[..., operator.add] 表示相应列表在状态更新时可以追加合并，避免后续节点覆盖之前节点添加的内容。
# - Annotated[..., add_messages] 使用 LangGraph 的消息合并规则维护对话消息列表。
# - MemoryContext 保存用户和租户等运行时上下文信息。
# - create_initial_memory_state() 根据用户问题创建一份干净的初始状态，并把问题包装成 HumanMessage 放入消息列表。
# 整体上，它为后续的意图识别、记忆检索、记忆提取和答复生成节点提供统一的数据约定。


# 用户记忆条目的结构。
# total=False 表示这些字段都是可选的，不必每条记忆都包含全部字段。
class UserMemoryItem(TypedDict, total=False):
    key: str                                  # 记忆的键或名称
    type: Literal["preference", "profile", "behavior", "note"]  # 记忆类别
    content: str                              # 记忆的具体内容
    confidence: float                         # 对这条记忆的置信度
    source: str                               # 记忆的来源


# LangGraph 工作流中各节点共享的状态结构。
class MemoryState(TypedDict):
    user_question: str                        # 用户当前提出的问题

    # 消息列表使用 LangGraph 的 add_messages 作为合并规则：
    # 更新状态时会合并新旧消息，而不是简单覆盖整个列表。
    messages: Annotated[list[AnyMessage], add_messages]

    short_summary: str | None                 # 对当前对话或问题的简短摘要

    # 以下列表使用 operator.add 作为合并规则：
    # 多个节点写入的列表会通过相加的方式追加合并。
    recalled_memories: Annotated[list[UserMemoryItem], operator.add]  # 检索到的已有记忆
    new_memories: Annotated[list[UserMemoryItem], operator.add]       # 本轮新提取的记忆

    # 用户意图只能是列出的几种之一，便于后续节点按意图分流。
    intent: Literal[
        "general",
        "remember_preference",
        "recall_preference",
        "ecommerce_service",
        "unknown",
    ]

    final_answer: str                         # 工作流生成的最终答复
    is_finished: bool                         # 是否已完成处理

    # 日志和错误列表同样采用追加合并规则。
    logs: Annotated[list[str], operator.add]   # 工作流运行日志
    errors: Annotated[list[str], operator.add] # 工作流运行中发现的错误


# 传给工作流节点的运行时上下文。
# dataclass 会自动生成初始化方法等常用方法。
@dataclass
class MemoryContext:
    user_id: str                              # 当前用户的标识
    tenant_id: str = "tenant_001"             # 租户标识；默认值为 tenant_001


# 根据用户问题创建一份初始状态。
def create_initial_memory_state(
    user_question: str,
) -> MemoryState:
    return {
        "user_question": user_question,

        # 将用户问题作为第一条人类消息放入对话历史。
        "messages": [
            HumanMessage(content=user_question)
        ],

        "short_summary": None,                # 初始时还没有摘要

        "recalled_memories": [],              # 初始时尚未检索记忆
        "new_memories": [],                   # 初始时尚未提取新记忆

        "intent": "unknown",                   # 意图尚未识别

        "final_answer": "",                   # 尚未生成最终答复
        "is_finished": False,                  # 工作流尚未完成

        "logs": [],                            # 暂无运行日志
        "errors": [],                           # 暂无错误
    }