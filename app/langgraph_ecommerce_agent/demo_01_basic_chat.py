import asyncio

# 导入用于构建电商智能体工作流图的工厂函数
from app.langgraph_ecommerce_agent.graph_factory import build_ecommerce_agent_graph

# 导入智能体运行时上下文和初始状态创建函数
from app.langgraph_ecommerce_agent.schemas import (
    EcommerceAgentContext,
    create_initial_state,
)

# 普通问题
# 构建一个电商智能体 LangGraph 应用，向它发送“你好，介绍一下你能做什么？”这条消息，并提供租户、用户、会话及线程信息。程序随后异步等待智能体完成处理，最后打印答复和执行日志。
# 其中，`ainvoke` 是异步调用入口；`thread_id` 用于标识对话线程；`recursion_limit` 限制图的递归执行次数；`EcommerceAgentContext` 则把本次运行所需的上下文信息传给智能体。

async def main():
    # 构建 LangGraph 智能体应用和存储对象
    # 这里暂时不使用 store，因此用 _store 表示
    app, _store = build_ecommerce_agent_graph()

    # 异步调用智能体，传入初始状态、运行配置和上下文
    result = await app.ainvoke(
        # 创建一条用户消息作为本次对话的初始状态
        create_initial_state("你好，介绍一下你能做什么？"),
        config={
            "configurable": {
                # 对话线程 ID，用于标识或恢复这条对话
                "thread_id": "thread_lg38_basic_chat"
            },
            # 限制图中节点递归执行的最大次数，避免流程无限循环
            "recursion_limit": 30,
        },
        # 提供本次运行的租户、用户和会话信息
        context=EcommerceAgentContext(
            tenant_id="tenant_001",
            user_id="u_10001",
            conversation_id="conv_basic_chat",
        ),
    )

    # 打印智能体生成的最终答复
    print("final_answer:")
    print(result["final_answer"])

    # 打印分隔线和运行日志，方便查看执行过程
    print("=" * 80)
    print("logs:")
    for log in result["logs"]:
        print("-", log)


# 只有直接运行此文件时，才启动异步主函数
if __name__ == "__main__":
    asyncio.run(main())