# 导入 LangGraph 的 Command，用于向暂停中的图恢复执行并传入人工审核结果。
from langgraph.types import Command

# 构建带有内存检查点的人工介入图。
from app.langgraph_hitl.graph_factory import build_memory_hitl_graph

# 创建图运行所需的初始状态。
from app.langgraph_hitl.schemas import create_initial_state


# 演示了一个退款处理图的四种场景：
# 1. 低风险退款：直接调用 app.invoke(...)，查看自动处理后的答复、是否需要人工确认以及日志。
# 2. 高风险退款并批准：第一次调用预期在人工审核处暂停；读取保存的状态后，用 Command(resume=...) 提交 approve 决定并继续执行。
# 3. 高风险退款并拒绝：暂停后提交 reject 决定，查看拒绝后的答复和处理结果。
# 4. 高风险退款并修改：暂停后提交 edit 决定及 edited_payload，让流程使用人工调整后的退款信息继续处理。
# 这个脚本测试四种情况。
# 第一种，低风险退款。
# 比如订单 10002，金额 199，未发货。
# 直接执行。
# 第二种，高风险 approve。
# 比如订单 10003，金额 1299，需要人工确认。
# 人工同意后继续执行退款。
# 第三种，高风险 reject。
# 人工拒绝后，不执行退款，返回拒绝原因。
# 第四种，高风险 edit。
# 人工修改退款金额后，再执行退款。
# 这就是一个完整的 Human-in-the-loop 流程。


def run_low_risk_refund(app):
    """运行低风险退款示例：预期由图自动处理，不需要人工确认。"""

    # thread_id 标识一次对话/工作流线程。
    # 配合内存检查点，图可以按线程保存和读取状态。
    config = {
        "configurable": {
            "thread_id": "thread_low_risk_refund"
        }
    }

    # 输入退款请求，并从初始状态开始执行图。
    result = app.invoke(
        create_initial_state("我的订单 10002 申请退款。"),
        config=config,
    )

    # 输出自动处理结果，便于观察图的最终状态和执行日志。
    print("低风险退款：")
    print("final_answer:", result["final_answer"])
    print("need_human_confirm:", result["need_human_confirm"])
    print("logs:")
    for log in result["logs"]:
        print("-", log)

    print("=" * 120)


def run_high_risk_refund_with_approve(app):
    """运行高风险退款示例，并在暂停后由人工批准。"""

    config = {
        "configurable": {
            "thread_id": "thread_high_risk_refund_approve"
        }
    }

    # 第一次执行：图处理退款请求。
    # 高风险请求预期会触发 interrupt，暂停并等待人工审核。
    first = app.invoke(
        create_initial_state("我的订单 10003 申请退款。"),
        config=config,
    )

    print("高风险退款第一次执行，应该 interrupt：")
    print(first)

    print("=" * 80)

    # 读取该线程暂停时保存的状态，查看图当前处理到哪一步、
    # 以及已经保存的状态数据。
    snapshot = app.get_state(config)
    print("当前 State:")
    print(snapshot.values)

    print("=" * 80)

    # 使用 Command(resume=...) 恢复暂停的图，并提交人工审核决定。
    # type 表示决定类型；reviewer_id 和 reason 记录审核人及审核理由。
    second = app.invoke(
        Command(resume={
            "type": "approve",
            "reviewer_id": "admin_001",
            "reason": "大额退款人工审核通过",
        }),
        config=config,
    )

    print("人工 approve 后恢复：")
    print("final_answer:", second["final_answer"])
    print("human_decision:", second["human_decision"])
    print("action_result:", second["action_result"])
    print("logs:")
    for log in second["logs"]:
        print("-", log)

    print("=" * 120)


def run_high_risk_refund_with_reject(app):
    """运行高风险退款示例，并在暂停后由人工拒绝。"""

    config = {
        "configurable": {
            "thread_id": "thread_high_risk_refund_reject"
        }
    }

    # 先运行到人工审核节点，预期在此暂停。
    first = app.invoke(
        create_initial_state("我的订单 10003 申请退款。"),
        config=config,
    )

    print("高风险退款第一次执行，应该 interrupt：")
    print(first)

    print("=" * 80)

    # 提交拒绝决定并恢复图。
    second = app.invoke(
        Command(resume={
            "type": "reject",
            "reviewer_id": "admin_002",
            "reason": "金额较大，需要进一步核实用户身份",
        }),
        config=config,
    )

    print("人工 reject 后恢复：")
    print("final_answer:", second["final_answer"])
    print("human_decision:", second["human_decision"])
    print("action_result:", second["action_result"])

    print("=" * 120)


def run_high_risk_refund_with_edit(app):
    """运行高风险退款示例，并由人工修改退款信息后批准/继续处理。"""

    config = {
        "configurable": {
            "thread_id": "thread_high_risk_refund_edit"
        }
    }

    # 先运行到人工审核节点，预期在此暂停。
    first = app.invoke(
        create_initial_state("我的订单 10003 申请退款。"),
        config=config,
    )

    print("高风险退款第一次执行，应该 interrupt：")
    print(first)

    print("=" * 80)

    # 提交 edit 决定，并通过 edited_payload 提供人工调整后的退款数据。
    # 恢复后的图会根据自身逻辑校验或使用这些修改后的数据。
    second = app.invoke(
        Command(resume={
            "type": "edit",
            "reviewer_id": "admin_003",
            "reason": "部分优惠券不可退，人工调整退款金额",
            "edited_payload": {
                "order_id": "10003",
                "amount": 1099.0,
                "currency": "CNY",
                "reason": "人工调整后退款金额",
            },
        }),
        config=config,
    )

    print("人工 edit 后恢复：")
    print("final_answer:", second["final_answer"])
    print("pending_payload:", second["pending_payload"])
    print("action_result:", second["action_result"])

    print("=" * 120)


def main():
    # 创建一个带内存检查点的 LangGraph 应用。
    # 多个示例共用同一个 app，但各自使用不同 thread_id，
    # 因而每个流程的状态彼此独立。
    app = build_memory_hitl_graph()

    # 依次演示自动处理、人工批准、人工拒绝和人工修改。
    run_low_risk_refund(app)
    run_high_risk_refund_with_approve(app)
    run_high_risk_refund_with_reject(app)
    run_high_risk_refund_with_edit(app)


# 只有直接运行此 Python 文件时才执行 main()；
# 被其他模块导入时，不会自动启动这些示例。
if __name__ == "__main__":
    main()