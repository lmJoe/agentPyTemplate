import asyncio

# 导入电商智能体工作流构建函数
from app.langgraph_ecommerce_agent.graph_factory import build_ecommerce_agent_graph

# 导入智能体上下文和初始状态创建函数
from app.langgraph_ecommerce_agent.schemas import (
    EcommerceAgentContext,
    create_initial_state,
)

# 用户偏好记忆
# 代码演示了智能体如何保存并使用用户偏好：
# 1. 第一轮告诉智能体：“回答客服问题时，先给结论，再给处理步骤。”程序打印智能体的回复，以及本轮新增的记忆。
# 2. 第二轮提出一个新问题，程序打印答复和检索到的记忆，用于观察智能体是否应用了之前保存的偏好。
# 3. 最后，代码通过 store.search(namespace) 查询并打印指定用户偏好命名空间中的记忆。


async def main():
    # 构建智能体应用和长期记忆存储对象
    app, store = build_ecommerce_agent_graph()

    # 设置对话线程 ID 和最大递归执行次数
    config = {
        "configurable": {
            "thread_id": "thread_lg38_memory_preference"
        },
        "recursion_limit": 30,
    }

    # 提供租户、用户和会话信息
    context = EcommerceAgentContext(
        tenant_id="tenant_001",
        user_id="u_10001",
        conversation_id="conv_memory_preference",
    )

    # 第一轮：告诉智能体记住回答客服问题时的偏好
    first = await app.ainvoke(
        create_initial_state("记住：以后回答客服问题，先给结论，再给处理步骤。"),
        config=config,
        context=context,
    )

    # 打印第一轮答复，以及本轮新增的记忆
    print("first:")
    print(first["final_answer"])
    print("new_memories:", first["new_memories"])
    print("=" * 80)

    # 第二轮：提出新问题，观察智能体是否能回忆起之前的偏好
    second = await app.ainvoke(
        create_initial_state("你好，介绍一下你能做什么？"),
        config=config,
        context=context,
    )

    # 打印第二轮答复，以及本轮检索到的记忆
    print("second:")
    print(second["final_answer"])
    print("recalled_memories:", second["recalled_memories"])
    print("=" * 80)

    # 指定记忆的命名空间，通常按租户、用户和记忆类别划分
    namespace = ("tenant_001", "u_10001", "preferences")

    # 搜索并打印该命名空间中保存的记忆
    print("store memories:")
    for item in store.search(namespace):
        print(item.key, item.value)


# 直接运行此文件时，启动异步主函数
if __name__ == "__main__":
    asyncio.run(main())