from langgraph.graph import END, START, StateGraph

# 导入共享状态类型和初始状态创建函数。
from app.langgraph_multi_agent.schemas import (
    MultiAgentState,
    create_initial_multi_agent_state,
)


# 这个例子重点不是功能。
# 重点是上下文控制。
# OrderAgent 不需要看到所有东西。
# RefundAgent 也不需要看到完整 messages。
# 每个 Agent 只拿自己需要的信息。
# 这就是 Multi-Agent 的 Context Engineering。
# 在多 agent handoff 场景里，官方文档也建议不要把完整 subagent 历史都传给下游 agent，因为会增加 token 成本，并可能让接收方被无关内部信息干扰。

# 演示了一个订单退款工作流，以及如何为不同 Agent 裁剪所需上下文：
# 1. planner_agent 生成查询订单、判断退款规则、组织回答这三个步骤。
# 2. order_agent 只提取用户问题和计划中与订单有关的内容，模拟查询订单状态。
# 3. refund_agent 只读取订单查询结果，判断退款规则。
# 4. answer_agent 汇总订单信息和退款规则，写入最终答案


def planner_agent(state: MultiAgentState) -> dict:
    """为订单退款问题生成处理步骤。"""
    plan = [
        "查询订单状态",
        "查询退款规则",
        "生成客服回答",
    ]

    return {
        "current_agent": "planner_agent",

        # 将计划写入共享状态。若 plan 使用 operator.add，
        # LangGraph 会把这份计划追加到已有的 plan 列表中。
        "plan": plan,
        "logs": ["planner_agent：生成任务计划"],
    }


def order_agent(state: MultiAgentState) -> dict:
    """使用精简后的上下文执行订单查询。"""
    # OrderAgent 只需要用户问题，以及计划中与订单有关的步骤。
    # 这里演示如何为单个 Agent 提取必要信息。
    local_context = {
        "user_question": state["user_question"],
        "plan": [
            item for item in state["plan"]
            if "订单" in item
        ],
    }

    return {
        "current_agent": "order_agent",

        # 示例中返回固定的订单查询结果。
        "order_result": {
            "agent_name": "order_agent",
            "success": True,
            "content": "订单 10002 当前为已付款，待发货。",
            "data": {
                "order_id": "10002",
                "status": "paid",
            },
            "confidence": 0.95,
        },

        # 记录本次 Agent 使用的上下文和查询结果摘要。
        "agent_trace": [
            {
                "agent_name": "order_agent",
                "input_summary": str(local_context),
                "output_summary": "订单状态查询完成",
                "next_agent": "refund_agent",
                "reason": "订单状态会影响退款规则",
            }
        ],

        "logs": ["order_agent：使用裁剪后的上下文完成订单查询"],
    }


def refund_agent(state: MultiAgentState) -> dict:
    """根据订单查询结果判断退款规则。"""
    # RefundAgent 不需要读取完整消息历史，只使用订单查询结果。
    order_result = state["order_result"] or {}
    local_context = {
        "order_result": order_result,
    }

    return {
        "current_agent": "refund_agent",

        # 示例中返回固定的退款判断结果。
        "refund_result": {
            "agent_name": "refund_agent",
            "success": True,
            "content": "未发货订单可以取消并退款。",
            "data": {
                # 保存本次判断使用的上下文，便于调试或审计。
                "used_context": local_context,
            },
            "confidence": 0.9,
        },

        "logs": ["refund_agent：只基于订单结果判断退款规则"],
    }


def answer_agent(state: MultiAgentState) -> dict:
    """组合订单状态和退款规则，生成最终客服回答。"""
    order_result = state["order_result"] or {}
    refund_result = state["refund_result"] or {}

    # 将两个 Agent 的文本结果拼接为一条回答。
    answer = (
        f"{order_result.get('content')}"
        f"{refund_result.get('content')}"
    )

    return {
        "current_agent": "answer_agent",
        "final_answer": answer,
        "is_finished": True,
        "logs": ["answer_agent：完成最终回答"],
    }


def build_graph():
    """创建并编译订单退款处理工作流。"""
    graph = StateGraph(MultiAgentState)

    # 注册计划、订单查询、退款判断和回答生成节点。
    graph.add_node("planner_agent", planner_agent)
    graph.add_node("order_agent", order_agent)
    graph.add_node("refund_agent", refund_agent)
    graph.add_node("answer_agent", answer_agent)

    # 按顺序连接各节点：计划 → 查询订单 → 判断退款 → 生成回答。
    graph.add_edge(START, "planner_agent")
    graph.add_edge("planner_agent", "order_agent")
    graph.add_edge("order_agent", "refund_agent")
    graph.add_edge("refund_agent", "answer_agent")
    graph.add_edge("answer_agent", END)

    # 编译图定义，生成可调用的工作流应用。
    return graph.compile()


def main():
    """运行订单退款示例，并打印最终答案、执行轨迹和日志。"""
    app = build_graph()

    result = app.invoke(
        create_initial_multi_agent_state(
            "我的订单 10002 可以退款吗？"
        )
    )

    print("final_answer:")
    print(result["final_answer"])

    print("=" * 80)
    print("agent_trace:")
    for item in result["agent_trace"]:
        print(item)

    print("=" * 80)
    print("logs:")
    for log in result["logs"]:
        print("-", log)


# 直接运行本文件时执行示例；作为模块导入时不自动运行。
if __name__ == "__main__":
    main()