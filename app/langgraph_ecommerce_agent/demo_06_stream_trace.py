import asyncio

# 导入电商智能体工作流构建函数
from app.langgraph_ecommerce_agent.graph_factory import build_ecommerce_agent_graph

# 导入智能体上下文和初始状态创建函数
from app.langgraph_ecommerce_agent.schemas import (
    EcommerceAgentContext,
    create_initial_state,
)

# stream 观察执行过程
# 代码用流式方式运行电商智能体，询问订单 10002 尚未发货时是否可以退款。
# `app.astream(...)` 会在工作流执行过程中逐步返回结果；
# `stream_mode="updates"` 表示输出各节点产生的状态更新。
# 循环收到每个更新后，代码会立即打印，方便追踪工作流的执行过程。


async def main():
    # 构建智能体应用和存储对象；本示例暂时不直接使用 store
    app, _store = build_ecommerce_agent_graph()

    # 设置对话线程 ID 和最大递归执行次数
    config = {
        "configurable": {
            "thread_id": "thread_lg38_stream_trace"
        },
        "recursion_limit": 30,
    }

    # 提供租户、用户和会话信息
    context = EcommerceAgentContext(
        tenant_id="tenant_001",
        user_id="u_10001",
        conversation_id="conv_stream_trace",
    )

    # 以流式方式运行智能体，逐步接收工作流各节点产生的更新
    async for chunk in app.astream(
        # 创建本次对话的初始用户消息
        create_initial_state("我的订单 10002 还没发货，可以退款吗？"),
        config=config,
        context=context,
        # updates 模式只输出各节点产生的状态更新
        stream_mode="updates",
    ):
        # 打印每次收到的更新，便于观察工作流执行过程
        print(chunk)


# 直接运行此文件时，启动异步主函数
if __name__ == "__main__":
    asyncio.run(main())