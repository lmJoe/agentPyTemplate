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

# Node 里访问 Store
# LangGraph 推荐通过 Runtime 在节点里访问 Store。
# 官方示例里，Graph 编译时传入 store=store，节点函数通过 runtime.store 搜索和写入记忆，同时通过 runtime.context.user_id 获取当前用户上下文。

# 代码演示了 LangGraph 如何在运行时使用用户的长期记忆：
# 1. 保存偏好：`app.store.put(...)` 将用户的回答风格偏好写入 InMemoryStore。
# 2. 按用户召回记忆：`recall_memory_node` 从 runtime.context 取得租户和用户 ID，再搜索对应的偏好命名空间。
# 3. 生成示例回答：`answer_node` 把召回的记忆整理成回答，并写入消息历史和 final_answer。
# 4. 记录运行过程：两个节点分别向 logs 添加日志，方便观察执行路径。


def recall_memory_node(
    state: MemoryState,
    runtime: Runtime[MemoryContext],
) -> dict:
    """根据运行时上下文，从长期记忆存储中召回用户偏好。"""

    # 使用租户 ID、用户 ID 和记忆类别组成命名空间，
    # 只搜索当前租户、当前用户的偏好记忆。
    namespace = (
        runtime.context.tenant_id,
        runtime.context.user_id,
        "preferences",
    )

    # 从图绑定的 store 中搜索该命名空间下的记忆条目。
    items = runtime.store.search(namespace)

    recalled_memories = []

    # 将存储条目转换成图状态所需的统一结构。
    for item in items:
        value = item.value
        recalled_memories.append({
            "key": item.key,
            "type": value.get("type", "preference"),
            "content": value.get("content", ""),
            "confidence": value.get("confidence", 0.8),
            "source": value.get("source", "store"),
        })

    # 返回的字段会合并到图状态中。
    return {
        "recalled_memories": recalled_memories,
        "logs": [f"recall_memory：召回 {len(recalled_memories)} 条长期记忆"],
    }


def answer_node(state: MemoryState) -> dict:
    """把召回的记忆整理成回答，并更新图状态。"""

    # 如果召回了记忆，就提取其内容；否则显示默认提示。
    if state["recalled_memories"]:
        memory_text = "\n".join(
            f"- {item['content']}"
            for item in state["recalled_memories"]
        )
    else:
        memory_text = "暂无长期记忆"

    # 这是示例文本拼接，并没有调用聊天模型。
    answer = (
        "我会结合你的长期偏好回答。\n\n"
        f"【召回记忆】\n{memory_text}"
    )

    # 追加 AI 回复，同时保存最终回答、完成标记和日志。
    return {
        "messages": [
            AIMessage(content=answer)
        ],
        "final_answer": answer,
        "is_finished": True,
        "logs": ["answer：基于长期记忆生成回答"],
    }


def build_graph():
    """构建并编译长期记忆示例图。"""

    # MemoryContext 是运行时上下文的结构定义，
    # 可在节点中通过 runtime.context 读取。
    graph = StateGraph(
        MemoryState,
        context_schema=MemoryContext,
    )

    # 注册节点，并按顺序连接执行路径。
    graph.add_node("recall_memory", recall_memory_node)
    graph.add_node("answer", answer_node)

    # 执行顺序：START -> 召回记忆 -> 生成回答 -> END。
    graph.add_edge(START, "recall_memory")
    graph.add_edge("recall_memory", "answer")
    graph.add_edge("answer", END)

    # store 保存可跨对话读取的长期记忆；
    # checkpointer 保存特定 thread_id 的图状态和对话进度。
    store = InMemoryStore()
    checkpointer = InMemorySaver()

    # 编译图时同时绑定长期记忆存储和状态检查点。
    return graph.compile(
        store=store,
        checkpointer=checkpointer,
    )


def main():
    app = build_graph()

    tenant_id = "tenant_001"
    user_id = "u_10001"

    # 必须与召回节点构造的命名空间一致，才能找到这条记忆。
    namespace = (tenant_id, user_id, "preferences")

    # 预先写入一条示例偏好，供本次调用的召回节点读取。
    app.store.put(
        namespace,
        "answer_style",
        {
            "type": "preference",
            "content": "用户喜欢口语化、不要太官方的回答。",
            "confidence": 0.95,
            "source": "manual_seed",
        },
    )

    # 调用图：初始状态包含用户问题，config 中的 thread_id 标识对话线程，
    # context 则提供本次运行所需的租户和用户信息。
    result = app.invoke(
        create_initial_memory_state("你应该怎么回答我？"),
        config={
            "configurable": {
                "thread_id": "thread_runtime_store_demo"
            }
        },
        context=MemoryContext(
            tenant_id=tenant_id,
            user_id=user_id,
        ),
    )

    # 打印最终回答和执行日志。
    print(result["final_answer"])
    print("=" * 80)
    print("logs:")
    for log in result["logs"]:
        print("-", log)


if __name__ == "__main__":
    main()