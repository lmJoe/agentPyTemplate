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

# Worker Agents 分工
# 例子里有三个 Worker。
# OrderAgent：查订单
# RefundAgent：判断退款规则
# AnswerAgent：组织最终回答
# 每个 Worker 只做自己的事情。这比一个大函数好维护很多。后面要替换真实能力时也简单：
# OrderAgent 换真实订单工具。
# RefundAgent 换 RAG 知识库。
# AnswerAgent 换 LLM 生成。


# 实现了一个订单退款处理流程，三个节点按固定顺序执行：
# 1. order_agent：从用户问题中提取订单号，查询订单并保存结果。
# 2. refund_agent：根据订单状态查找退款规则；订单查询失败时记录无法判断。
# 3. answer_agent：组合订单状态和退款规则，生成最终回答，并标记工作流完成。



def order_agent(state: MultiAgentState) -> dict:
    """从用户问题中提取订单号并查询订单。"""
    # 从用户问题中查找订单号，再调用模拟服务查询订单。
    order_id = extract_order_id(state["user_question"])
    result = mock_query_order(order_id)

    return {
        "current_agent": "order_agent",

        # 将查询结果统一保存为 WorkerResult 格式。
        "order_result": {
            "agent_name": "order_agent",
            "success": result["success"],
            "content": result["message"],
            "data": result.get("data") or {},
            "confidence": 0.95,
        },

        # 记录订单查询过程及后续处理方向。
        "agent_trace": [
            {
                "agent_name": "order_agent",
                "input_summary": state["user_question"],
                "output_summary": result["message"],
                "next_agent": "refund_agent",
                "reason": "退款问题需要继续判断售后规则",
            }
        ],

        "logs": ["order_agent：订单查询完成"],
    }


def refund_agent(state: MultiAgentState) -> dict:
    """根据订单查询结果判断退款规则。"""
    # 若状态中没有订单结果，则用空字典兜底，避免直接访问 None。
    order_result = state["order_result"] or {}

    if not order_result.get("success"):
        # 订单查询失败时，无法根据订单状态判断退款规则。
        content = "订单查询失败，无法判断退款规则。"
        success = False
    else:
        # 查询成功时，根据订单状态获取对应的退款规则。
        order_data = order_result.get("data") or {}
        policy = mock_refund_policy(order_data.get("status"))
        content = policy
        success = True

    return {
        "current_agent": "refund_agent",

        # 保存退款规则判断结果。
        "refund_result": {
            "agent_name": "refund_agent",
            "success": success,
            "content": content,
            "data": {},
            "confidence": 0.9,
        },

        # 记录退款判断过程，并将后续步骤交给回答节点。
        "agent_trace": [
            {
                "agent_name": "refund_agent",
                "input_summary": str(order_result),
                "output_summary": content,
                "next_agent": "answer_agent",
                "reason": "退款规则判断完成，交给回答 Agent",
            }
        ],

        "logs": ["refund_agent：退款规则判断完成"],
    }


def answer_agent(state: MultiAgentState) -> dict:
    """汇总订单状态和退款规则，生成用户可读的最终回答。"""
    # 获取前两个节点写入的结果；缺失时以空字典处理。
    order_result = state["order_result"] or {}
    refund_result = state["refund_result"] or {}

    if not order_result.get("success"):
        # 查询失败时直接告诉用户检查订单号。
        answer = "没有查询到订单，请您检查订单号是否正确。"
    else:
        # 查询成功时，组合订单的展示状态和退款规则。
        order_data = order_result.get("data") or {}
        answer = (
            f"您的订单状态是：{order_data.get('status_text')}。"
            f"{refund_result.get('content')}"
        )

    return {
        "current_agent": "answer_agent",
        "final_answer": answer,
        "is_finished": True,

        # 记录最终答案的来源和生成原因。
        "agent_trace": [
            {
                "agent_name": "answer_agent",
                "input_summary": "订单结果 + 退款规则",
                "output_summary": answer,
                "next_agent": None,
                "reason": "生成最终用户回答",
            }
        ],

        "logs": ["answer_agent：最终回答完成"],
    }


def build_graph():
    """创建并编译订单查询、退款判断和回答生成的工作流。"""
    graph = StateGraph(MultiAgentState)

    # 注册三个处理节点。
    graph.add_node("order_agent", order_agent)
    graph.add_node("refund_agent", refund_agent)
    graph.add_node("answer_agent", answer_agent)

    # 定义固定执行顺序：查询订单 → 判断退款规则 → 生成回答。
    graph.add_edge(START, "order_agent")
    graph.add_edge("order_agent", "refund_agent")
    graph.add_edge("refund_agent", "answer_agent")
    graph.add_edge("answer_agent", END)

    # 编译图定义，生成可调用的工作流应用。
    return graph.compile()


def main():
    """运行订单退款示例，并打印答案、处理结果和执行轨迹。"""
    app = build_graph()

    # 为示例问题创建初始状态并运行工作流。
    result = app.invoke(
        create_initial_multi_agent_state(
            "我的订单 10002 可以退款吗？"
        )
    )

    # 打印最终回答。
    print("final_answer:")
    print(result["final_answer"])

    print("=" * 80)

    # 打印订单查询节点的结果。
    print("order_result:")
    print(result["order_result"])

    print("=" * 80)

    # 打印退款规则判断节点的结果。
    print("refund_result:")
    print(result["refund_result"])

    print("=" * 80)

    # 逐条打印所有 Agent 的执行轨迹。
    print("agent_trace:")
    for item in result["agent_trace"]:
        print(item)


# 直接运行本文件时执行示例；作为模块导入时不自动运行。
if __name__ == "__main__":
    main()