from langchain_core.messages import HumanMessage

# 导入前面定义的 LangGraph 构建函数。
from app.langgraph_memory.demo_01_short_term_memory import build_graph

# thread 记忆隔离
# 如何用不同的 thread_id 隔离不同对话的短期记忆：
# - run_chat() 把消息发送到指定的 thread，并打印该 thread 保存的消息记录。
# - 用户 A 使用 thread_user_a，用户 B 使用 thread_user_b。两个 ID 对应不同的对话状态，彼此不会混在一起。
# - 后续再次使用相同的 ID 时，LangGraph 会从 checkpointer 恢复该 thread 的状态，因此可以接着之前的对话运行。

# 向指定 thread 发送一条用户消息，并打印该 thread 当前的消息记录。
def run_chat(app, thread_id: str, content: str):
    # thread_id 用来标识对话。
    # 相同的 thread_id 会继续同一段对话，不同的 thread_id 则拥有各自独立的状态。
    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    # 调用 LangGraph 应用，将用户消息作为本轮输入。
    # checkpointer 会根据 config 中的 thread_id 加载并保存对应的状态。
    result = app.invoke(
        {
            "messages": [
                HumanMessage(content=content)
            ]
        },
        config=config,
    )

    print("thread_id:", thread_id)
    print("message_count:", len(result["messages"]))  # 打印当前 thread 的消息总数

    # 按顺序打印当前 thread 中的消息类型和内容。
    for message in result["messages"]:
        print(message.type, ":", message.content)

    print("=" * 80)


def main():
    app = build_graph()  # 构建聊天图；图中的 checkpointer 负责保存短期对话状态

    # 用户 A 和用户 B 使用不同的 thread_id，各自拥有独立的对话历史。
    run_chat(app, "thread_user_a", "我叫用户 A。")
    run_chat(app, "thread_user_b", "我叫用户 B。")

    # 再次使用各自的 thread_id，分别接续之前的对话。
    run_chat(app, "thread_user_a", "你还记得我是谁吗？")
    run_chat(app, "thread_user_b", "你还记得我是谁吗？")


if __name__ == "__main__":
    main()