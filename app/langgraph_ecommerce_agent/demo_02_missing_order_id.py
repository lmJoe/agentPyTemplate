import asyncio

# 导入用于构建电商智能体工作流图的函数
from app.langgraph_ecommerce_agent.graph_factory import build_ecommerce_agent_graph

# 导入运行上下文、初始状态创建函数和追加用户消息函数
from app.langgraph_ecommerce_agent.schemas import (
    EcommerceAgentContext,
    append_user_message,
    create_initial_state,
)

# 缺订单号，多轮续聊
# 代码演示了分两轮完成订单查询：
# 1. 第一轮用户只说“帮我查一下订单”，没有提供订单号。程序调用智能体，并打印答复、识别出的意图和订单号。
# 2. 第二轮用户补充订单号 10002。程序用相同的 thread_id 和上下文继续对话，让智能体结合前一轮内容处理查询，并打印订单信息。
# 同一个 thread_id 里有 checkpoint，Graph 可以继承上一轮意图和状态继续处理。短期记忆就是 thread-scoped state，通过 checkpointer 在同一个 thread 里保存和恢复。


async def main():
    # 构建智能体应用和存储对象；本示例暂时不直接使用 store
    app, _store = build_ecommerce_agent_graph()

    # 配置本次对话的线程 ID 和图的最大递归执行次数
    # 两次调用使用同一配置，以便继续同一个对话线程
    config = {
        "configurable": {
            # 线程 ID 相同即视为同一段对话，可继承此前的消息历史
            "thread_id": "thread_lg38_missing_order_id"
        },
        # 限制单次运行中图节点的最大执行次数，防止异常情况下无限循环
        "recursion_limit": 30,
    }

    # 设置本次运行的租户、用户和会话信息
    # 两次调用使用同一个 context，保持会话身份一致
    context = EcommerceAgentContext(
        tenant_id="tenant_001",
        user_id="u_10001",
        conversation_id="conv_missing_order_id",
    )

    # 第一次调用：用户只提出查订单，但没有提供订单号
    first = await app.ainvoke(  # 返回本轮执行结束后的完整图状态
        create_initial_state("帮我查一下订单。"),
        config=config,
        context=context,
    )

    # 打印第一次调用的结果，查看智能体识别的意图和订单号
    print("first:")
    print("final_answer:", first["final_answer"])
    print("intent:", first["intent"])
    print("order_id:", first["order_id"])
    print("=" * 80)

    # 第二次调用：在同一个线程中补充订单号
    # append_user_message 会把这条消息追加到已有对话状态中
    second = await app.ainvoke(  # 续聊结果同样返回更新后的完整状态
        append_user_message("订单号是 10002。"),
        config=config,
        context=context,
    )

    # 打印补充订单号后的处理结果，包括订单详情
    print("second:")
    print("final_answer:", second["final_answer"])
    print("intent:", second["intent"])
    print("order_id:", second["order_id"])
    print("order_info:", second["order_info"])


# 直接运行此文件时，启动异步主函数
if __name__ == "__main__":
    asyncio.run(main())