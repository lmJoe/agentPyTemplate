import uuid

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
# 写入用户偏好记忆
# 演示写入长期记忆。
# 这里有个非常重要的规则：用户明确说“记住”时，才写入长期记忆。
# 这能减少记忆污染。
# 不要用户随便说一句话，你就自动存长期记忆。
# 尤其是用户临时状态、情绪、一次性需求，不要乱存。

# 代码演示了如何识别用户的记忆意图，并将用户明确提出的偏好保存到 LangGraph 的长期记忆存储中：
# 1. classify_memory_intent_node 根据关键词判断用户是在要求记住偏好、查询偏好，还是表达一般意图。
# 2. write_preference_node 将用户输入保存到 InMemoryStore，并生成唯一的记忆 key。
# 3. MemoryContext 提供租户和用户信息，用于构造记忆命名空间。
# 4. main 执行图，并通过 store.search() 查看写入的记忆。



def classify_memory_intent_node(state: MemoryState) -> dict:
    """根据用户问题，判断是否要保存偏好或查询偏好。"""

    question = state["user_question"]

    # 使用简单的关键词规则识别意图。
    # 当前代码只做分类，后续图流程还没有根据 intent 分支。
    if "记住" in question or "以后回答" in question or "以后你" in question:
        intent = "remember_preference"
    elif "你记得" in question or "我的偏好" in question:
        intent = "recall_preference"
    else:
        intent = "general"

    return {
        "intent": intent,
        "logs": [f"classify_memory_intent：intent={intent}"],
    }


def write_preference_node(
    state: MemoryState,
    runtime: Runtime[MemoryContext],
) -> dict:
    """把用户提出的偏好写入长期记忆存储。"""

    # 按租户、用户和记忆类别组织数据，隔离不同用户的记忆。
    namespace = (
        runtime.context.tenant_id,
        runtime.context.user_id,
        "preferences",
    )

    # 示例中直接将整条用户输入作为记忆内容。
    content = state["user_question"]

    # 用结构化字段保存记忆，方便后续检索和处理。
    memory = {
        "type": "preference",
        "content": content,
        "confidence": 0.85,
        "source": "user_explicit_request",
    }

    # 生成唯一 key，避免覆盖同一命名空间下已有的记忆。
    memory_key = f"pref_{uuid.uuid4().hex}"

    # 将记忆写入运行时提供的长期记忆 store。
    runtime.store.put(
        namespace,
        memory_key,
        memory,
    )

    # 更新图状态：记录新记忆、最终回答、完成标记和日志。
    return {
        "new_memories": [
            {
                "key": memory_key,
                **memory,
            }
        ],
        "final_answer": "好的，我已经记住你的这个偏好。",
        "is_finished": True,
        "messages": [
            AIMessage(content="好的，我已经记住你的这个偏好。")
        ],
        "logs": [f"write_preference：写入记忆 key={memory_key}"],
    }


def build_graph():
    """构建并编译偏好记忆写入流程。"""

    graph = StateGraph(
        MemoryState,
        context_schema=MemoryContext,
    )

    # 注册意图分类节点和写入偏好节点。
    graph.add_node("classify_memory_intent", classify_memory_intent_node)
    graph.add_node("write_preference", write_preference_node)

    # 当前流程始终执行写入节点：
    # START -> 意图分类 -> 写入偏好 -> END。
    graph.add_edge(START, "classify_memory_intent")
    graph.add_edge("classify_memory_intent", "write_preference")
    graph.add_edge("write_preference", END)

    # store 保存长期记忆；checkpointer 保存图运行状态。
    store = InMemoryStore()
    checkpointer = InMemorySaver()

    app = graph.compile(
        store=store,
        checkpointer=checkpointer,
    )

    # 同时返回 store，方便在图外查询已写入的记忆。
    return app, store


def main():
    app, store = build_graph()

    tenant_id = "tenant_001"
    user_id = "u_10001"

    # 执行图。context 提供当前运行对应的租户和用户信息。
    result = app.invoke(
        create_initial_memory_state(
            "记住：以后回答面试题，要给我口语化话术和代码示例。"
        ),
        config={
            "configurable": {
                "thread_id": "thread_write_preference_demo"
            }
        },
        context=MemoryContext(
            tenant_id=tenant_id,
            user_id=user_id,
        ),
    )

    # 打印节点返回的确认文字和本轮新写入的记忆。
    print("final_answer:", result["final_answer"])
    print("new_memories:", result["new_memories"])

    print("=" * 80)

    # 在图外搜索该用户的偏好记忆，验证写入结果。
    namespace = (tenant_id, user_id, "preferences")
    items = store.search(namespace)

    print("store memories:")
    for item in items:
        print(item.key, item.value)


if __name__ == "__main__":
    main()