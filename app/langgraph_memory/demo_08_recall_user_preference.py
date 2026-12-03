from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore

from app.langgraph_memory.schemas import (
    MemoryContext,
    MemoryState,
    create_initial_memory_state,
)

# 召回用户偏好记忆

# 代码演示了如何从 LangGraph 的长期记忆存储中召回用户偏好，并据此组织回答：
# 1. main() 先把两条偏好写入 InMemoryStore。
# 2. recall_preference_node 根据运行时提供的租户和用户 ID 搜索对应记忆。
# 3. answer_with_preference_node 将召回的偏好整理成回答，并写入图状态。
# 4. 图按“召回偏好 → 生成回答”的顺序执行，最后打印回答和日志。


def recall_preference_node(
    state: MemoryState,
    runtime: Runtime[MemoryContext],
) -> dict:
    """从长期记忆存储中读取当前用户已保存的偏好。"""

    # 根据租户 ID、用户 ID 和记忆类别构造命名空间，
    # 只查找当前用户的偏好记忆。
    namespace = (
        runtime.context.tenant_id,
        runtime.context.user_id,
        "preferences",
    )

    # 搜索该命名空间下的所有偏好记忆。
    items = runtime.store.search(namespace)

    recalled = []

    # 把存储条目转换为统一的数据结构。
    # get() 中的默认值用于兼容缺少部分字段的记忆数据。
    for item in items:
        value = item.value
        recalled.append({
            "key": item.key,
            "type": value.get("type", "preference"),
            "content": value.get("content", ""),
            "confidence": value.get("confidence", 0.8),
            "source": value.get("source", "store"),
        })

    return {
        "recalled_memories": recalled,
        "logs": [f"recall_preference：召回 {len(recalled)} 条偏好"],
    }


def answer_with_preference_node(state: MemoryState) -> dict:
    """根据召回的偏好组织回答。"""

    # 没有找到记忆时，明确告知用户当前没有记录。
    if not state["recalled_memories"]:
        answer = "我还没有记录到你的长期偏好。"
    else:
        # 将所有偏好内容整理成列表。
        preference_text = "\n".join(
            f"- {memory['content']}"
            for memory in state["recalled_memories"]
        )

        answer = (
            "我记得你的这些偏好：\n"
            f"{preference_text}\n\n"
            "后续回答我会尽量按这些要求来。"
        )

    # 更新最终回答、完成标记、消息历史和运行日志。
    return {
        "final_answer": answer,
        "is_finished": True,
        "messages": [
            AIMessage(content=answer)
        ],
        "logs": ["answer_with_preference：回答完成"],
    }


def build_graph():
    """构建并编译偏好召回流程。"""

    graph = StateGraph(
        MemoryState,
        context_schema=MemoryContext,
    )

    # 注册读取偏好和生成回答两个节点。
    graph.add_node("recall_preference", recall_preference_node)
    graph.add_node("answer_with_preference", answer_with_preference_node)

    # 执行顺序：START -> 读取偏好 -> 生成回答 -> END。
    graph.add_edge(START, "recall_preference")
    graph.add_edge("recall_preference", "answer_with_preference")
    graph.add_edge("answer_with_preference", END)

    # store 保存长期记忆，checkpointer 保存图的运行状态。
    store = InMemoryStore()
    checkpointer = InMemorySaver()

    app = graph.compile(
        store=store,
        checkpointer=checkpointer,
    )

    # 返回 store，供 main() 写入示例记忆。
    return app, store


def main():
    app, store = build_graph()

    tenant_id = "tenant_001"
    user_id = "u_10001"

    # 该命名空间要与 recall_preference_node 中的结构一致。
    namespace = (tenant_id, user_id, "preferences")

    # 预先写入两条示例偏好，供图中的召回节点读取。
    store.put(
        namespace,
        "answer_style",
        {
            "type": "preference",
            "content": "回答要口语化，不要太像官方文档。",
            "confidence": 0.95,
            "source": "manual_seed",
        },
    )

    store.put(
        namespace,
        "code_style",
        {
            "type": "preference",
            "content": "涉及代码时，要给完整可运行示例。",
            "confidence": 0.95,
            "source": "manual_seed",
        },
    )

    # 调用图：输入用户问题，并通过 context 提供租户和用户信息。
    result = app.invoke(
        create_initial_memory_state("你记得我的偏好吗？"),
        config={
            "configurable": {
                "thread_id": "thread_recall_preference_demo"
            }
        },
        context=MemoryContext(
            tenant_id=tenant_id,
            user_id=user_id,
        ),
    )

    # 打印回答和各节点产生的日志。
    print(result["final_answer"])
    print("=" * 80)
    print("logs:")
    for log in result["logs"]:
        print("-", log)


if __name__ == "__main__":
    main()