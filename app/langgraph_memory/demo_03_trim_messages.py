from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langchain_core.messages.utils import (
    count_tokens_approximately,
    trim_messages,
)
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages


# trim_messages 裁剪消息 这个例子演示的是裁剪消息。
# 注意，trim_messages 是在调用模型前裁剪上下文。
# 它不一定删除 State 里的原始 messages。
# 可以理解成：State 里保存完整历史；调用模型时只拿一部分。真实项目里，要根据 token、模型上下文和业务要求决定保留多少

# 定义对话状态：`TrimMemoryState` 中的 messages 保存消息历史，`final_answer` 保存节点输出的回答。
# 构建简单图：图只有一个 chat 节点，执行顺序为 START → chat → END。
# 保存多轮状态：`InMemorySaver` 和固定的 thread_id 让每轮调用都能读取并延续同一线程的消息历史。
# 裁剪历史消息：`trim_messages` 按近似 token 数限制历史长度，并尽量保留最近的对话。
# 输出统计信息：每轮打印裁剪前后的消息数量，以及当前状态里的消息总数。


class TrimMemoryState(TypedDict):
    # 对话消息列表。add_messages 会把新消息追加到已有消息中，
    # 并按消息 ID 更新已有消息。
    messages: Annotated[list[AnyMessage], add_messages]

    # 保存本轮节点生成的最终回答。
    final_answer: str


def chat_node(state: TrimMemoryState) -> dict:
    """处理一轮对话：裁剪历史消息，并生成一条说明消息数量的回复。"""

    # 根据 token 预算裁剪消息历史。
    # strategy="last"：优先保留最近的消息。
    # max_tokens=128：裁剪后消息的近似 token 数不超过 128。
    # start_on="human"：让保留的消息从用户消息开始，避免留下孤立的 AI 回复。
    # end_on=("human", "ai")：允许保留的消息以用户或 AI 消息结束。
    trimmed_messages = trim_messages(
        state["messages"],
        strategy="last",
        token_counter=count_tokens_approximately,
        max_tokens=128,
        start_on="human",
        end_on=("human", "ai"),
    )

    # 这里只用裁剪结果统计消息数，并未把裁剪后的内容交给模型生成回答。
    answer = (
        f"原始消息数量：{len(state['messages'])}，"
        f"裁剪后消息数量：{len(trimmed_messages)}。"
    )

    # 返回值会更新图状态：
    # messages 中的 AIMessage 会通过 add_messages 追加到对话历史；
    # final_answer 则被更新为本轮生成的说明文字。
    return {
        "messages": [
            AIMessage(content=answer)
        ],
        "final_answer": answer,
    }


def build_graph():
    """创建并编译一个只有 chat 节点的 LangGraph。"""

    graph = StateGraph(TrimMemoryState)

    # 注册处理节点。
    graph.add_node("chat", chat_node)

    # 定义执行顺序：START -> chat -> END。
    graph.add_edge(START, "chat")
    graph.add_edge("chat", END)

    # 使用内存检查点保存图状态。
    # 同一个 thread_id 的多次调用会复用该线程的历史状态；
    # 程序退出后，内存中的状态不会持久保存。
    checkpointer = InMemorySaver()

    return graph.compile(checkpointer=checkpointer)


def main():
    app = build_graph()

    # thread_id 用来标识一段对话。
    # 每次 invoke 使用相同配置，LangGraph 会从检查点恢复该线程状态。
    config = {
        "configurable": {
            "thread_id": "thread_trim_messages_demo"
        }
    }

    # 模拟连续的五轮用户输入。
    questions = [
        "第一轮：我叫大伟。",
        "第二轮：我在学习 LangGraph。",
        "第三轮：我想做电商客服 Agent。",
        "第四轮：我想让回答更口语化。",
        "第五轮：请总结一下你现在记住了什么。",
    ]

    for question in questions:
        # 输入本轮用户消息。由于 thread_id 相同，历史状态会从检查点恢复。
        result = app.invoke(
            {
                "messages": [
                    HumanMessage(content=question)
                ],
                "final_answer": "",
            },
            config=config,
        )

        # 打印本轮输入、节点生成的说明，以及当前状态中的消息总数。
        print("question:", question)
        print("final_answer:", result["final_answer"])
        print("total_messages:", len(result["messages"]))
        print("=" * 80)


if __name__ == "__main__":
    main()