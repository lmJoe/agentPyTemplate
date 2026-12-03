import asyncio

# 导入 LangGraph 的 Command，用于向暂停的工作流发送恢复指令
from langgraph.types import Command

# 导入电商智能体工作流构建函数
from app.langgraph_ecommerce_agent.graph_factory import build_ecommerce_agent_graph

# 导入运行上下文和初始状态创建函数
from app.langgraph_ecommerce_agent.schemas import (
    EcommerceAgentContext,
    create_initial_state,
)

# 高风险退款 HITL
# 代码演示了 人在工作流中审核（HITL，Human-in-the-Loop） 的两种处理方式：
# - 审核通过：首次执行遇到大额退款申请时，工作流预期会暂停并等待人工决定。代码查看暂停时的状态，再通过 Command(resume=...) 发送 approve 指令，恢复执行并打印最终答复和操作结果。
# - 人工修改：另一个独立线程中，工作流再次暂停等待审核。代码发送 edit 指令和修改后的退款数据，然后打印最终答复及待处理数据。


async def run_approve_case():
    """演示人工审核通过后，恢复退款工作流。"""

    # 构建智能体应用和存储对象；本示例暂时不直接使用 store
    app, _store = build_ecommerce_agent_graph()

    # 设置工作流配置。同一 thread_id 用于后续恢复同一条工作流
    config = {
        "configurable": {
            "thread_id": "thread_lg38_hitl_approve"
        },
        "recursion_limit": 30,
    }

    # 设置本次运行的租户、用户和会话信息
    context = EcommerceAgentContext(
        tenant_id="tenant_001",
        user_id="u_10001",
        conversation_id="conv_hitl_approve",
    )

    # 首次运行退款申请。大额退款场景预期会暂停，等待人工审核
    first = await app.ainvoke(
        create_initial_state("我的订单 10003 申请大额退款。"),
        config=config,
        context=context,
    )

    # 打印首次执行结果，查看工作流暂停时返回的内容
    print("第一次执行，应该触发 interrupt：")
    print(first)

    # 获取并打印当前工作流状态，检查暂停时保存的数据
    print("=" * 80)
    print("当前 state：")
    snapshot = await app.aget_state(config)
    print(snapshot.values)

    # 发送人工审核通过的决定，恢复之前暂停的工作流
    print("=" * 80)
    print("人工 approve 后恢复：")

    second = await app.ainvoke(
        Command(
            resume={
                "type": "approve",  # 审核决定：通过
                "reviewer_id": "admin_001",  # 审核人标识
                "reason": "大额退款人工审核通过",  # 审核说明
            }
        ),
        config=config,
        context=context,
    )

    # 打印恢复执行后的最终答复和退款操作结果
    print("final_answer:")
    print(second["final_answer"])

    print("=" * 80)
    print("action_result:")
    print(second["action_result"])


async def run_edit_case():
    """演示人工修改退款数据后，恢复退款工作流。"""

    # 构建一个新的智能体应用
    app, _store = build_ecommerce_agent_graph()

    # 使用独立的 thread_id，避免和 approve 示例的工作流状态混在一起
    config = {
        "configurable": {
            "thread_id": "thread_lg38_hitl_edit"
        },
        "recursion_limit": 30,
    }

    # 设置本次运行的租户、用户和会话信息
    context = EcommerceAgentContext(
        tenant_id="tenant_001",
        user_id="u_10001",
        conversation_id="conv_hitl_edit",
    )

    # 首次运行退款申请，预期工作流会暂停并等待人工审核
    await app.ainvoke(
        create_initial_state("我的订单 10003 申请大额退款。"),
        config=config,
        context=context,
    )

    # 人工修改退款信息后，向暂停的工作流发送恢复指令
    second = await app.ainvoke(
        Command(
            resume={
                "type": "edit",  # 审核决定：修改申请内容
                "reviewer_id": "admin_002",  # 审核人标识
                "reason": "优惠券不可退，只退实付金额",  # 修改原因
                "edited_payload": {
                    "order_id": "10003",  # 订单号
                    "amount": 1099.0,  # 人工调整后的退款金额
                    "currency": "CNY",  # 币种
                    "reason": "人工修改后的退款金额",  # 退款原因
                },
            }
        ),
        config=config,
        context=context,
    )

    # 打印修改审核后的答复和待处理的退款数据
    print("edit case final_answer:")
    print(second["final_answer"])
    print("pending_payload:")
    print(second["pending_payload"])


async def main():
    # 先运行人工审核通过的示例
    await run_approve_case()

    # 打印分隔线，再运行人工编辑退款信息的示例
    print("=" * 120)
    await run_edit_case()


# 直接运行此文件时，启动异步主函数
if __name__ == "__main__":
    asyncio.run(main())