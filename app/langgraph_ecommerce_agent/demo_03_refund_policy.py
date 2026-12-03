import asyncio

# 导入用于构建电商智能体工作流图的函数
from app.langgraph_ecommerce_agent.graph_factory import build_ecommerce_agent_graph

# 导入智能体上下文和初始状态创建函数
from app.langgraph_ecommerce_agent.schemas import (
    EcommerceAgentContext,
    create_initial_state,
)

# 退款规则查询

async def main():
    # 构建智能体应用和存储对象；本示例暂时不直接使用 store
    app, _store = build_ecommerce_agent_graph()

    # 异步调用智能体，询问订单未发货时是否可以退款
    result = await app.ainvoke(
        # 将用户问题创建为本次对话的初始状态
        create_initial_state("我的订单 10002 还没发货，可以退款吗？"),
        config={
            "configurable": {
                # 用于标识本次对话线程
                "thread_id": "thread_lg38_refund_policy"
            },
            # 限制工作流图的最大递归执行次数
            "recursion_limit": 30,
        },
        # 提供租户、用户和会话信息
        context=EcommerceAgentContext(
            tenant_id="tenant_001",
            user_id="u_10001",
            conversation_id="conv_refund_policy",
        ),
    )

    # 打印智能体生成的最终答复
    print("final_answer:")
    print(result["final_answer"])

    # 打印退款政策相关答复
    print("=" * 80)
    print("policy_answer:")
    print(result["policy_answer"])

    # 打印回答所依据的来源
    print("=" * 80)
    print("sources:")
    for source in result["sources"]:
        print(source)

    # 打印工作流执行日志
    print("=" * 80)
    print("logs:")
    for log in result["logs"]:
        print("-", log)


# 直接运行此文件时，启动异步主函数
if __name__ == "__main__":
    asyncio.run(main())