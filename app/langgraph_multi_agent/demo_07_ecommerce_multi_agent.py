from typing import Literal

# 导入 LangGraph 的图结构、开始节点和结束节点标记。
from langgraph.graph import END, START, StateGraph

# 导入模拟业务服务：提取订单号、查询订单和获取退款规则。
from app.langgraph_multi_agent.mock_services import (
    extract_order_id,
    mock_query_order,
    mock_refund_policy,
)

# 导入共享状态类型和初始状态创建函数。
from app.langgraph_multi_agent.schemas import (
    MultiAgentState,
    create_initial_multi_agent_state,
)


# 代码构建了一个包含分类、订单查询、退款规则判断、风险评估、回答审核和改写的客服工作流：
# 1. supervisor_agent 判断问题类型，并选择后续处理路径。
# 2. order_agent 查询订单；退款或退货问题会继续进入 refund_agent 和 risk_agent。
# 3. answer_agent 汇总已有信息，生成客服回答草稿。
# 4. reviewer_agent 检查回答是否包含“保证”“一定”“立即到账”等风险用语。
# 5. 如果审核不通过且还有重试机会，`rewrite_answer_agent` 会替换相关措辞，再返回审核节点；否则进入 finish_agent 输出最终答案。


def supervisor_agent(state: MultiAgentState) -> dict:
    """根据用户问题分类，并生成处理计划和首个目标节点。"""
    question = state["user_question"]

    # 退款或退货问题需要查询订单、判断退款规则并评估风险。
    if "退款" in question or "退货" in question:
        next_agent = "order_agent"
        task_type = "ecommerce"
        plan = [
            "查询订单状态",
            "判断退款规则",
            "评估回答风险",
            "生成客服回答",
            "检查回答质量",
        ]
    # 物流或一般订单问题也需要查询订单，但不进入退款判断流程。
    elif "物流" in question or "订单" in question:
        next_agent = "order_agent"
        task_type = "ecommerce"
        plan = [
            "查询订单状态",
            "生成客服回答",
            "检查回答质量",
        ]
    else:
        # 没有匹配到订单相关关键词时，按普通问题处理。
        next_agent = "answer_agent"
        task_type = "general"
        plan = ["直接生成普通回答"]

    return {
        "current_agent": "supervisor_agent",
        "next_agent": next_agent,
        "task_type": task_type,
        "plan": plan,

        # 记录分类结果和路由决策，便于追踪工作流。
        "logs": [f"supervisor_agent：next_agent={next_agent}"],
        "agent_trace": [
            {
                "agent_name": "supervisor_agent",
                "input_summary": question,
                "output_summary": f"task_type={task_type}, next_agent={next_agent}",
                "next_agent": next_agent,
                "reason": "根据用户问题判断客服任务类型",
            }
        ],
    }


def route_after_supervisor(
    state: MultiAgentState,
) -> Literal["order_agent", "answer_agent"]:
    """根据 supervisor_agent 的决策选择首个处理节点。"""
    if state["next_agent"] == "order_agent":
        return "order_agent"

    return "answer_agent"


def order_agent(state: MultiAgentState) -> dict:
    """提取订单号并查询订单信息。"""
    order_id = extract_order_id(state["user_question"])
    result = mock_query_order(order_id)

    return {
        "current_agent": "order_agent",

        # 把模拟服务的返回值整理成统一的 WorkerResult 结构。
        "order_result": {
            "agent_name": "order_agent",
            "success": result["success"],
            "content": result["message"],
            "data": result.get("data") or {},
            "confidence": 0.95,
        },

        "logs": [f"order_agent：{result['message']}"],
        "agent_trace": [
            {
                "agent_name": "order_agent",
                "input_summary": state["user_question"],
                "output_summary": result["message"],
                "next_agent": "refund_agent",
                "reason": "订单结果会决定后续退款或回答逻辑",
            }
        ],
    }


def route_after_order(
    state: MultiAgentState,
) -> Literal["refund_agent", "answer_agent"]:
    """判断订单查询后是否还需要处理退款规则。"""
    if "退款" in state["user_question"] or "退货" in state["user_question"]:
        return "refund_agent"

    return "answer_agent"


def refund_agent(state: MultiAgentState) -> dict:
    """根据订单状态查询对应的退款规则。"""
    order_result = state["order_result"] or {}

    if not order_result.get("success"):
        # 查询订单失败时，没有足够信息判断退款规则。
        content = "订单未查询成功，无法判断退款规则。"
        success = False
    else:
        # 查询成功后，将订单状态交给退款规则服务。
        order_data = order_result.get("data") or {}
        content = mock_refund_policy(order_data.get("status"))
        success = True

    return {
        "current_agent": "refund_agent",
        "refund_result": {
            "agent_name": "refund_agent",
            "success": success,
            "content": content,
            "data": {},
            "confidence": 0.9,
        },
        "logs": ["refund_agent：退款规则判断完成"],
        "agent_trace": [
            {
                "agent_name": "refund_agent",
                "input_summary": str(order_result),
                "output_summary": content,
                "next_agent": "risk_agent",
                "reason": "退款建议需要风险评估",
            }
        ],
    }


def risk_agent(state: MultiAgentState) -> dict:
    """根据订单状态和退款判断结果评估回答风险。"""
    order_result = state["order_result"] or {}
    refund_result = state["refund_result"] or {}

    order_data = order_result.get("data") or {}
    status = order_data.get("status")

    if status == "shipped":
        # 已发货订单需要谨慎表达，不能承诺直接退款。
        content = "中风险：订单已发货，不能直接承诺立即退款。"
        confidence = 0.9
    elif not refund_result.get("success"):
        # 缺少有效退款判断结果时，不能给出确定结论。
        content = "高风险：缺少订单信息，不能给确定退款结论。"
        confidence = 0.9
    else:
        content = "低风险：可以按规则给出退款建议。"
        confidence = 0.9

    return {
        "current_agent": "risk_agent",
        "analysis_result": {
            "agent_name": "risk_agent",
            "success": True,
            "content": content,
            "data": {
                "risk_text": content,
            },
            "confidence": confidence,
        },
        "logs": ["risk_agent：风险评估完成"],
    }


def answer_agent(state: MultiAgentState) -> dict:
    """汇总可用的订单、退款和风险信息，生成回答草稿。"""
    order_result = state["order_result"]
    refund_result = state["refund_result"]
    risk_result = state["analysis_result"]

    if not order_result:
        # 没有订单查询结果，说明这是普通问题。
        answer = "这是普通问题，可以直接回答。"
    elif not order_result.get("success"):
        # 查询节点有返回结果，但没有查到对应订单。
        answer = "没有查询到订单，请您检查订单号是否正确。"
    else:
        order_data = order_result.get("data") or {}
        answer = f"您的订单状态是：{order_data.get('status_text')}。"

        # 退款结果和风险结果可能不存在，因此按存在情况追加。
        if refund_result:
            answer += refund_result.get("content", "")

        if risk_result:
            answer += f" 风险提示：{risk_result.get('content')}"

    return {
        "current_agent": "answer_agent",

        # 先保存为报告草稿，之后交给审核节点检查。
        "report_result": {
            "agent_name": "answer_agent",
            "success": True,
            "content": answer,
            "data": {},
            "confidence": 0.86,
        },
        "logs": ["answer_agent：客服回答草稿完成"],
    }


def reviewer_agent(state: MultiAgentState) -> dict:
    """检查回答中是否包含可能造成过度承诺的词语。"""
    report = state["report_result"] or {}
    content = report.get("content", "")

    # 这些词语可能构成对退款或到账结果的过度承诺。
    risky_words = ["保证", "一定", "立即到账"]

    # 只要回答包含任一风险词，就判定审核不通过。
    has_risky_word = any(word in content for word in risky_words)

    if has_risky_word:
        review_content = "审核不通过：回答里包含过度承诺。"
        passed = False
    else:
        review_content = "审核通过：回答没有明显过度承诺。"
        passed = True

    return {
        "current_agent": "reviewer_agent",
        "review_result": {
            "agent_name": "reviewer_agent",
            "success": passed,
            "content": review_content,
            "data": {
                "passed": passed,
            },
            "confidence": 0.9,
        },
        "logs": [f"reviewer_agent：{review_content}"],
    }


def route_after_reviewer(
    state: MultiAgentState,
) -> Literal["finish", "rewrite"]:
    """根据审核结果决定结束流程，或改写后再次审核。"""
    review = state["review_result"] or {}
    data = review.get("data") or {}

    if data.get("passed"):
        return "finish"

    # 审核未通过且还可以重试时，返回改写节点。
    if state["retry_count"] < state["max_retry"]:
        return "rewrite"

    # 重试次数已达到上限时结束流程。
    return "finish"


def rewrite_answer_agent(state: MultiAgentState) -> dict:
    """替换风险用语，改写回答后等待再次审核。"""
    report = state["report_result"] or {}
    content = report.get("content", "")

    # 用更审慎的表达替换可能构成过度承诺的词语。
    rewritten = (
        content
        .replace("保证", "通常")
        .replace("一定", "一般")
        .replace("立即到账", "以实际到账时间为准")
    )

    return {
        "current_agent": "rewrite_answer_agent",

        # 记录一次重写尝试，并保存改写后的草稿。
        "retry_count": state["retry_count"] + 1,
        "report_result": {
            "agent_name": "rewrite_answer_agent",
            "success": True,
            "content": rewritten,
            "data": {},
            "confidence": 0.88,
        },
        "logs": ["rewrite_answer_agent：已根据审核意见改写回答"],
    }


def finish_agent(state: MultiAgentState) -> dict:
    """将当前回答草稿设为最终答案，并标记工作流完成。"""
    report = state["report_result"] or {}

    return {
        "current_agent": "finish_agent",
        "final_answer": report.get("content", ""),
        "is_finished": True,
        "logs": ["finish_agent：输出最终客服回答"],
    }


def build_graph():
    """创建并编译含分类、订单处理、审核和改写流程的工作流。"""
    graph = StateGraph(MultiAgentState)

    # 注册工作流中的各个节点。
    graph.add_node("supervisor_agent", supervisor_agent)
    graph.add_node("order_agent", order_agent)
    graph.add_node("refund_agent", refund_agent)
    graph.add_node("risk_agent", risk_agent)
    graph.add_node("answer_agent", answer_agent)
    graph.add_node("reviewer_agent", reviewer_agent)
    graph.add_node("rewrite_answer_agent", rewrite_answer_agent)
    graph.add_node("finish_agent", finish_agent)

    # 工作流从问题分类节点开始。
    graph.add_edge(START, "supervisor_agent")

    # 分类后按任务类型进入订单查询或直接生成回答。
    graph.add_conditional_edges(
        "supervisor_agent",
        route_after_supervisor,
        {
            "order_agent": "order_agent",
            "answer_agent": "answer_agent",
        },
    )

    # 订单查询完成后，退款或退货问题继续检查退款规则；
    # 其他订单问题直接生成回答。
    graph.add_conditional_edges(
        "order_agent",
        route_after_order,
        {
            "refund_agent": "refund_agent",
            "answer_agent": "answer_agent",
        },
    )

    # 退款规则判断后进行风险评估，再生成回答草稿并审核。
    graph.add_edge("refund_agent", "risk_agent")
    graph.add_edge("risk_agent", "answer_agent")
    graph.add_edge("answer_agent", "reviewer_agent")

    # 审核通过后结束；不通过时先改写，再回到审核节点。
    graph.add_conditional_edges(
        "reviewer_agent",
        route_after_reviewer,
        {
            "finish": "finish_agent",
            "rewrite": "rewrite_answer_agent",
        },
    )
    graph.add_edge("rewrite_answer_agent", "reviewer_agent")
    graph.add_edge("finish_agent", END)

    return graph.compile()


def main():
    """运行多个客服问题示例，并打印最终回答和工作流日志。"""
    app = build_graph()

    questions = [
        "我的订单 10002 可以退款吗？",
        "我的订单 10001 可以退款吗？",
        "帮我查一下订单 10002。",
        "你好。",
    ]

    for question in questions:
        # 每个问题都创建独立状态，并设置图执行步数上限。
        result = app.invoke(
            create_initial_multi_agent_state(question),
            config={
                "recursion_limit": 20
            },
        )

        print("question:", question)
        print("final_answer:", result["final_answer"])
        print("logs:")
        for log in result["logs"]:
            print("-", log)
        print("=" * 120)


# 直接运行本文件时执行示例；作为模块导入时不自动运行。
if __name__ == "__main__":
    main()