from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

# 最小短期记忆
# 核心点有两个：messages 使用 add_messages、graph 编译时使用 checkpointer
# 只要两次 invoke 使用同一个 thread_id，第二轮就能看到第一轮 messages。
# 这就是最基础的短期记忆。

# 创建了一个简单的 LangGraph 聊天流程，并用 InMemorySaver 在程序运行期间保存对话状态。
# - ChatMemoryState 定义图的状态，其中 messages 用来保存对话历史。
# - chat_node 读取最后一条消息，并返回一条简单的 AI 回复，回复里还包含当前消息数量。
# - build_graph() 创建只有一个聊天节点的流程：从 START 进入 chat，然后到 END。
# - InMemorySaver 配合 thread_id 保存和恢复某个对话的状态。
# - main() 用相同的 thread_id 调用两次图应用，演示两轮消息属于同一个对话。



# 定义图中共享的状态结构。
class ChatMemoryState(TypedDict):
    # messages 是对话消息列表。
    # add_messages 会按消息 ID 合并消息；新消息会追加到已有对话中。
    messages: Annotated[list[AnyMessage], add_messages]


# 聊天节点：读取当前状态中的消息，并返回一条 AI 回复。
def chat_node(state: ChatMemoryState) -> dict:
    last_message = state["messages"][-1]       # 获取当前消息列表的最后一条消息
    message_count = len(state["messages"])     # 统计当前 thread 中的消息数

    return {
        # 返回的消息会通过 add_messages 合并到状态中。
        "messages": [
            AIMessage(
                content=(
                    f"我收到你的消息：{last_message.content}。"
                    f"当前 thread 里一共有 {message_count} 条消息。"
                )
            )
        ]
    }


# 创建并编译 LangGraph 工作流。
def build_graph():
    graph = StateGraph(ChatMemoryState)        # 创建以 ChatMemoryState 为状态结构的图

    graph.add_node("chat", chat_node)          # 注册聊天节点

    graph.add_edge(START, "chat")              # 从入口节点进入 chat
    graph.add_edge("chat", END)                # chat 执行后结束本轮流程

    # 使用内存保存每个 thread 的状态，使多次调用可以延续对话。
    # 数据只保存在当前进程的内存中，程序结束后不会持久保留。
    checkpointer = InMemorySaver()

    return graph.compile(checkpointer=checkpointer)


def main():
    app = build_graph()                        # 构建可调用的图应用

    # thread_id 用来区分不同对话。 同一个 thread_id 恢复同一段对话
    # 两次 invoke 使用相同的 thread_id，因此会继续同一段对话状态。
    config = {
        "configurable": {
            "thread_id": "thread_memory_demo_001"
        }
    }

    # 第一次调用：发送用户的第一条消息。
    first = app.invoke(
        {
            "messages": [
                HumanMessage(content="我叫大伟。")
            ]
        },
        config=config,
    )

    print("first:")
    for message in first["messages"]:
        print(message.type, ":", message.content)

    print("=" * 80)

    # 第二次调用：使用相同的 thread_id，继续之前的对话。
    second = app.invoke(
        {
            "messages": [
                HumanMessage(content="你还记得我刚才说什么吗？")
            ]
        },
        config=config,
    )

    print("second:")
    for message in second["messages"]:
        print(message.type, ":", message.content)


if __name__ == "__main__":
    main()