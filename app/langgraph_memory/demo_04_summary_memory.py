from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

# 摘要记忆 Summary Memory
# 摘要记忆适合长对话。
# 但是摘要也有风险。
# 如果摘要错了，后续 Agent 会一直带着错误摘要。
# 所以真实项目里，摘要要注意：
# 1.不要过度推断
# 2.不要过度简化
# 3.要加入用户没说过的信息
# 4.重要事实尽量结构化
# 5.摘要要可更新  
# 6.必要时保留原始消息索引

# 代码演示了一个简单的摘要记忆流程：
# 1. InMemorySaver 根据固定的 thread_id 保存多轮对话状态。
# 2. summarize_if_needed_node 在消息数量达到 6 条时，取最近 4 条之前的消息作为早期对话材料，并更新 short_summary。
# 3. answer_node 取摘要和最近 4 条消息，拼接成回答，并将回答追加到消息历史。
# 4. 每次调用都会经过摘要节点和回答节点，最后打印当前摘要和回答。


class SummaryMemoryState(TypedDict):
    # 对话历史。add_messages 会将新消息追加到已有历史中。
    messages: Annotated[list[AnyMessage], add_messages]

    # 对早期对话的简短摘要；还没有生成摘要时为 None。
    short_summary: str | None

    # 当前轮次生成的最终回答。
    final_answer: str


def summarize_if_needed_node(state: SummaryMemoryState) -> dict:
    """当消息足够多时，生成早期对话摘要。"""

    messages = state["messages"]

    # 消息少于 6 条时暂不生成摘要，保留现有摘要。
    if len(messages) < 6:
        return {
            "short_summary": state.get("short_summary"),
        }

    # 取最近 4 条之前的消息，作为早期对话的摘要材料。
    old_text = "\n".join(
        f"{message.type}: {message.content}"
        for message in messages[:-4]
    )

    # 教学示例：这里用固定文本和部分原始内容模拟摘要。
    # 实际项目中可调用总结模型，并根据 old_text 生成摘要。
    summary = (
        "早期对话摘要：用户提到过自己叫大伟，"
        "正在学习 LangGraph，并且想做电商客服 Agent。"
        f"\n原始摘要依据：{old_text[:120]}..."
    )

    return {
        "short_summary": summary
    }


def answer_node(state: SummaryMemoryState) -> dict:
    """结合已有摘要和最近消息，构造本轮回答。"""

    # 如果还没有摘要，就使用默认提示。
    summary = state.get("short_summary") or "暂无摘要"

    # 只选取最近 4 条消息，避免把完整历史都放进回答上下文。
    recent_messages = state["messages"][-4:]

    # 将最近消息整理成便于阅读的文本。
    recent_text = "\n".join(
        f"{message.type}: {message.content}"
        for message in recent_messages
    )

    # 示例回答只是把摘要和近期消息拼接起来，并没有调用聊天模型。
    answer = (
        "我会结合摘要和最近消息回答。\n\n"
        f"【摘要】{summary}\n\n"
        f"【最近消息】\n{recent_text}"
    )

    # 更新对话历史并保存本轮最终回答。
    return {
        "messages": [
            AIMessage(content=answer)
        ],
        "final_answer": answer,
    }


def build_graph():
    """创建并编译摘要记忆示例图。"""

    graph = StateGraph(SummaryMemoryState)

    # 注册摘要节点和回答节点。
    graph.add_node("summarize_if_needed", summarize_if_needed_node)
    graph.add_node("answer", answer_node)

    # 执行顺序：START -> 摘要节点 -> 回答节点 -> END。
    graph.add_edge(START, "summarize_if_needed")
    graph.add_edge("summarize_if_needed", "answer")
    graph.add_edge("answer", END)

    # 在内存中保存每个线程的图状态。
    # 相同 thread_id 的调用会延续同一段对话；程序退出后状态不会保留。
    checkpointer = InMemorySaver()

    return graph.compile(checkpointer=checkpointer)


def main():
    app = build_graph()

    # thread_id 标识这段对话。循环中每次调用使用相同 ID，
    # 因此可以读取并延续之前保存的消息历史。
    config = {
        "configurable": {
            "thread_id": "thread_summary_memory_demo"
        }
    }

    # 模拟连续六轮用户输入。
    questions = [
        "我叫大伟。",
        "我正在学习 LangGraph。",
        "我想做电商客服 Agent。",
        "我希望回答口语化一点。",
        "我还想要代码完整。",
        "请你总结一下你记住了什么。",
    ]

    for question in questions:
        # 将本轮用户消息传入图，并读取对应线程的历史状态。
        result = app.invoke(
            {
                "messages": [
                    HumanMessage(content=question)
                ],
                "short_summary": None,
                "final_answer": "",
            },
            config=config,
        )

        # 打印本轮输入、当前摘要，以及回答的前 300 个字符。
        print("question:", question)
        print("summary:", result["short_summary"])
        print("final_answer:", result["final_answer"][:300])
        print("=" * 80)


if __name__ == "__main__":
    main()