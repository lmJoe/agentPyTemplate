from typing import Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

# 校验人工输入
# 要校验：
# type 是否是 approve / reject / edit
# reviewer_id 是否存在
# edit 时 edited_payload 是否存在
# amount 是否合法

# 演示如何让 LangGraph 暂停等待人工审核，并在恢复前校验人工提交的数据：
# 1. review_node 使用 interrupt(...) 暂停流程，把待审核内容和可选操作交给调用方。
# 2. 调用方通过 Command(resume=...) 提交审核结果。示例提交的是 edit，并把金额改为 1099.0。
# 3. validate_decision 检查决定类型、审核人 ID，以及 edit 时的修改数据。
# 4. route_after_review 根据错误列表，将流程分流到 invalid 或 valid 节点。
# 5. 最后生成审核输入合法或不合法的答复。


# 定义这个审核流程会读写的状态字段及其类型。
class ValidateState(TypedDict):
    pending_payload: dict       # 等待人工审核的业务数据，例如订单号、金额
    human_decision: dict | None # 人工提交的审核决定；尚未审核时为 None
    final_answer: str           # 流程最终生成的答复
    errors: list[str]           # 输入校验错误列表


def validate_decision(decision: dict) -> list[str]:
    """校验人工提交的审核决定，返回发现的错误。"""

    errors = []

    decision_type = decision.get("type")

    # 决定类型必须是允许的操作之一。
    if decision_type not in ["approve", "reject", "edit"]:
        errors.append("type 必须是 approve / reject / edit")

    # 每个决定都需要提供审核人 ID。
    if not decision.get("reviewer_id"):
        errors.append("reviewer_id 不能为空")

    # edit 决定还必须带上合法的修改后数据。
    if decision_type == "edit":
        edited_payload = decision.get("edited_payload")

        if not isinstance(edited_payload, dict):
            errors.append("edit 时 edited_payload 必须是 dict")
        else:
            amount = edited_payload.get("amount")

            # 修改后的退款金额必须是大于 0 的整数或浮点数。
            if not isinstance(amount, int | float) or amount <= 0:
                errors.append("edited_payload.amount 必须是大于 0 的数字")

    return errors


def review_node(state: ValidateState) -> dict:
    """暂停流程并等待人工提交决定，然后校验该决定。"""

    # interrupt 会把审核信息交给调用方，并暂停当前图。
    # 调用方通过 Command(resume=...) 提交审核结果后，图会从这里恢复。
    decision = interrupt({
        "type": "validate_review",
        "pending_payload": state["pending_payload"],
        "options": ["approve", "reject", "edit"],
    })

    # 恢复后，decision 是外部通过 Command(resume=...) 传入的值。
    errors = validate_decision(decision)

    if errors:
        # 将审核决定和错误写入状态，交给后续的 invalid 节点处理。
        return {
            "human_decision": decision,
            "errors": errors,
            "final_answer": "人工审核输入不合法，需要重新提交。",
        }

    # 校验通过时，记录审核决定并清空错误列表。
    return {
        "human_decision": decision,
        "errors": [],
    }


def route_after_review(
    state: ValidateState,
) -> Literal["invalid", "valid"]:
    """根据校验结果决定进入失败分支还是成功分支。"""

    if state["errors"]:
        return "invalid"

    return "valid"


def invalid_node(state: ValidateState) -> dict:
    """将所有输入错误整理为最终答复。"""

    return {
        "final_answer": "审核失败：" + "；".join(state["errors"])
    }


def valid_node(state: ValidateState) -> dict:
    """审核输入合法时，生成包含审核决定的答复。"""

    return {
        "final_answer": f"审核通过，决策为：{state['human_decision']}"
    }


def build_graph():
    """创建并编译带内存检查点的人工审核验证图。"""

    graph = StateGraph(ValidateState)

    # 注册流程节点。
    graph.add_node("review", review_node)
    graph.add_node("invalid", invalid_node)
    graph.add_node("valid", valid_node)

    # 新流程从人工审核节点开始。
    graph.add_edge(START, "review")

    # review 完成后，根据 errors 是否为空进行分流。
    graph.add_conditional_edges(
        "review",
        route_after_review,
        {
            "invalid": "invalid",
            "valid": "valid",
        },
    )

    # 成功和失败分支都会结束流程。
    graph.add_edge("invalid", END)
    graph.add_edge("valid", END)

    # 内存检查点用于保存暂停时的状态，以便之后恢复。
    # 进程结束后，内存中的检查点不会保留。
    checkpointer = InMemorySaver()

    return graph.compile(checkpointer=checkpointer)


def main():
    app = build_graph()

    # thread_id 用于标识这次流程。
    # 恢复暂停流程时需要使用相同的 thread_id。
    config = {
        "configurable": {
            "thread_id": "thread_validate_human_input"
        }
    }

    # 第一次调用：传入待审核数据和状态初始值。
    # 执行到 interrupt 时，图会暂停并等待人工决定。
    first = app.invoke(
        {
            "pending_payload": {
                "order_id": "10003",
                "amount": 1299.0,
            },
            "human_decision": None,
            "final_answer": "",
            "errors": [],
        },
        config=config,
    )

    print("first:")
    print(first)

    print("=" * 80)

    # 第二次调用：用 Command(resume=...) 恢复之前暂停的流程，
    # 并提交一条 edit 决定及修改后的退款金额。
    second = app.invoke(
        Command(resume={
            "type": "edit",
            "reviewer_id": "admin_001",
            "edited_payload": {
                "order_id": "10003",
                "amount": 1099.0,
            },
        }),
        config=config,
    )

    print("second:")
    print(second)


# 只有直接运行该文件时才执行 main()；
# 被其他模块导入时不会自动运行。
if __name__ == "__main__":
    main()