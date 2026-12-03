import uuid
from typing import Literal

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

# 把前面介绍的长期记忆读写和意图路由组合成一个简单工作流：
# 1. 识别意图：`classify_intent_node` 根据关键词区分记忆写入、偏好查询、电商客服和普通问题。
# 2. 保存偏好：用户要求“记住”或“以后……”时，`write_memory_node` 将输入写进 InMemoryStore。
# 3. 查询或使用偏好：查询偏好和电商客服问题都会先执行 recall_memory_node，再分别进入对应的回答节点。
# 4. 执行三轮演示：`main()` 依次保存偏好、查询偏好，再提出退款问题，展示同一个用户的偏好如何被后续流程读取。

# Memory 写入策略：推荐写入
# 1. 用户明确要求记住的偏好
# 2. 多次重复出现的稳定偏好
# 3. 对未来任务有明显帮助的信息
# 4. 用户主动确认过的信息
# 5. 业务上允许保存的信息
# 不推荐写入：
# 1. 临时情绪
# 2. 一次性需求
# 3. 模糊猜测
# 4. 敏感信息
# 5. API Key / 密码 / 令牌
# 6. 用户没有确认的身份推断
# 7. 不稳定的短期状态

# Memory 召回策略：推荐：
# 1. 只召回当前任务相关记忆
# 2. 限制数量，比如 top 3 / top 5
# 3. 按 namespace 隔离
# 4. 按 memory type 过滤
# 5. 低置信度记忆不要直接使用
# 6. 敏感记忆不要进入 Prompt

# Memory 和权限
# 不是所有记忆都能被所有节点读取。

# 普通客服节点：
# 只能读取回答风格偏好。

# 风控节点：
# 可以读取风险相关历史行为。

# 财务节点：
# 可以读取退款审批历史摘要。

# 普通 Chat 节点：
# 不应该读取敏感业务记忆。


# Memory 和隐私安全
# 记忆系统要注意：
# 1. 不保存密钥
# 2. 不保存密码
# 3. 不保存完整身份证
# 4. 不保存完整银行卡
# 5. 不保存超出业务必要范围的信息
# 6. 支持用户删除记忆
# 7. 支持后台查看和审计
# 8. 支持租户隔离
# 9. 支持记忆过期
# 10. 支持记忆来源追踪

# Memory 污染问题
# Memory 污染指：Agent 记住了错误、不稳定、不该记的信息，后续一直影响回答。
# 解决方法
# 1. 明确记忆写入条件
# 2. 给记忆加 confidence
# 3. 给记忆加 source
# 4. 支持更新和删除
# 5. 对重要记忆要求用户确认
# 6. 低置信度记忆不直接影响回答

def classify_intent_node(state: MemoryState) -> dict:
    """根据用户问题中的关键词判断意图。"""

    question = state["user_question"]

    # 用简单规则区分记忆写入、记忆查询、电商客服和普通问题。
    if "记住" in question or "以后" in question:
        intent = "remember_preference"
    elif "我的偏好" in question or "你记得" in question:
        intent = "recall_preference"
    elif "订单" in question or "退款" in question or "物流" in question:
        intent = "ecommerce_service"
    else:
        intent = "general"

    return {
        "intent": intent,
        "logs": [f"classify_intent：intent={intent}"],
    }


def route_by_intent(
    state: MemoryState,
) -> Literal["remember", "recall", "service", "general"]:
    """把识别出的意图转换为图中的路由名称。"""

    if state["intent"] == "remember_preference":
        return "remember"

    if state["intent"] == "recall_preference":
        return "recall"

    if state["intent"] == "ecommerce_service":
        return "service"

    return "general"


def write_memory_node(
    state: MemoryState,
    runtime: Runtime[MemoryContext],
) -> dict:
    """将用户明确提出的偏好写入长期记忆。"""

    # 按租户、用户和记忆类别隔离记忆数据。
    namespace = (
        runtime.context.tenant_id,
        runtime.context.user_id,
        "preferences",
    )

    # 示例中直接把用户的整条输入保存为偏好内容。
    memory = {
        "type": "preference",
        "content": state["user_question"],
        "confidence": 0.85,
        "source": "user_explicit_request",
    }

    # 使用随机 UUID 生成唯一 key，避免覆盖其他记忆。
    key = f"pref_{uuid.uuid4().hex}"

    runtime.store.put(namespace, key, memory)

    answer = "好的，我已经记住这个偏好。"

    return {
        "new_memories": [
            {
                "key": key,
                **memory,
            }
        ],
        "final_answer": answer,
        "is_finished": True,
        "messages": [
            AIMessage(content=answer)
        ],
        "logs": [f"write_memory：写入偏好 key={key}"],
    }


def recall_memory_node(
    state: MemoryState,
    runtime: Runtime[MemoryContext],
) -> dict:
    """从长期记忆存储中读取当前用户的偏好。"""

    namespace = (
        runtime.context.tenant_id,
        runtime.context.user_id,
        "preferences",
    )

    items = runtime.store.search(namespace)

    memories = []

    # 把存储条目整理成统一结构，并为缺失字段提供默认值。
    for item in items:
        value = item.value
        memories.append({
            "key": item.key,
            "type": value.get("type", "preference"),
            "content": value.get("content", ""),
            "confidence": value.get("confidence", 0.8),
            "source": value.get("source", "store"),
        })

    return {
        "recalled_memories": memories,
        "logs": [f"recall_memory：召回 {len(memories)} 条记忆"],
    }


def answer_recall_node(state: MemoryState) -> dict:
    """向用户展示已经记录的偏好。"""

    if not state["recalled_memories"]:
        answer = "我现在还没有记录到你的长期偏好。"
    else:
        # 将每条偏好整理成列表。
        text = "\n".join(
            f"- {memory['content']}"
            for memory in state["recalled_memories"]
        )
        answer = f"我记得你的偏好：\n{text}"

    return {
        "final_answer": answer,
        "is_finished": True,
        "messages": [
            AIMessage(content=answer)
        ],
        "logs": ["answer_recall：回答偏好记忆"],
    }


def ecommerce_service_node(state: MemoryState) -> dict:
    """结合召回的偏好，生成电商客服场景的示例回答。"""

    # 将召回的偏好内容合并为文本。
    preference_text = "\n".join(
        memory["content"]
        for memory in state["recalled_memories"]
    )

    if preference_text:
        answer = (
            "我会结合你的偏好来回答。\n"
            f"你的偏好：{preference_text}\n\n"
            "针对电商客服问题：我会先给结论，再补充处理建议。"
        )
    else:
        answer = (
            "这是电商客服问题。"
            "我会先判断订单、退款或物流场景，再给处理建议。"
        )

    return {
        "final_answer": answer,
        "is_finished": True,
        "messages": [
            AIMessage(content=answer)
        ],
        "logs": ["ecommerce_service：结合记忆完成客服回答"],
    }


def general_answer_node(state: MemoryState) -> dict:
    """处理未归类到记忆或电商客服场景的普通问题。"""

    # 示例中返回固定文字；实际项目可以在这里调用 ChatModel。
    answer = "这是普通问题，可以走普通 ChatModel。"

    return {
        "final_answer": answer,
        "is_finished": True,
        "messages": [
            AIMessage(content=answer)
        ],
        "logs": ["general_answer：普通回答"],
    }


def build_graph():
    """构建并编译包含意图路由和记忆读写的工作流。"""

    graph = StateGraph(
        MemoryState,
        context_schema=MemoryContext,
    )

    # 注册意图识别、记忆读写和回答节点。
    graph.add_node("classify_intent", classify_intent_node)
    graph.add_node("write_memory", write_memory_node)
    graph.add_node("recall_memory", recall_memory_node)
    graph.add_node("answer_recall", answer_recall_node)
    graph.add_node("ecommerce_service", ecommerce_service_node)
    graph.add_node("general_answer", general_answer_node)

    # 每次运行都先识别用户意图。
    graph.add_edge(START, "classify_intent")

    # 根据意图选择后续节点。
    graph.add_conditional_edges(
        "classify_intent",
        route_by_intent,
        {
            "remember": "write_memory",
            "recall": "recall_memory",
            "service": "recall_memory",
            "general": "general_answer",
        },
    )

    # 记忆召回后，再判断这是偏好查询还是电商客服请求。
    graph.add_conditional_edges(
        "recall_memory",
        lambda state: (
            "answer_recall"
            if state["intent"] == "recall_preference"
            else "service"
        ),
        {
            "answer_recall": "answer_recall",
            "service": "ecommerce_service",
        },
    )

    # 各回答节点执行完毕后结束本轮图运行。
    graph.add_edge("write_memory", END)
    graph.add_edge("answer_recall", END)
    graph.add_edge("ecommerce_service", END)
    graph.add_edge("general_answer", END)

    # store 用于长期记忆读写，checkpointer 用于保存线程运行状态。
    store = InMemoryStore()
    checkpointer = InMemorySaver()

    app = graph.compile(
        store=store,
        checkpointer=checkpointer,
    )

    return app, store


def main():
    app, store = build_graph()

    # context 提供每次运行需要的租户和用户信息。
    context = MemoryContext(
        tenant_id="tenant_001",
        user_id="u_10001",
    )

    # 三次调用使用相同 thread_id，表示同一个对话线程。
    config = {
        "configurable": {
            "thread_id": "thread_ecommerce_memory_demo"
        }
    }

    # 第一轮：要求记住偏好，图会把输入写入长期记忆。
    first = app.invoke(
        create_initial_memory_state(
            "记住：以后回答客服问题，先给结论，再给处理步骤。"
        ),
        config=config,
        context=context,
    )

    print("first:")
    print(first["final_answer"])
    print("=" * 80)

    # 第二轮：查询已保存的偏好。
    second = app.invoke(
        create_initial_memory_state(
            "你记得我的偏好吗？"
        ),
        config=config,
        context=context,
    )

    print("second:")
    print(second["final_answer"])
    print("=" * 80)

    # 第三轮：提出电商客服问题。
    # 图会先召回偏好，再生成客服场景的示例回答。
    third = app.invoke(
        create_initial_memory_state(
            "我的订单 10002 可以退款吗？"
        ),
        config=config,
        context=context,
    )

    print("third:")
    print(third["final_answer"])
    print("=" * 80)

    # 打印第三轮执行过程中产生的日志。
    print("logs:")
    for log in third["logs"]:
        print("-", log)


if __name__ == "__main__":
    main()