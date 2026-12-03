from typing import Literal

# 导入 LangGraph 的图结构、开始节点和结束节点标记。
from langgraph.graph import END, START, StateGraph

# Command 用于在节点返回状态更新的同时，指定下一个执行节点。
from langgraph.types import Command

# 导入共享状态类型和初始状态创建函数。
from app.langgraph_multi_agent.schemas import (
    MultiAgentState,
    create_initial_multi_agent_state,
)

# Command Handoff
# Handoff 是 Multi-Agent 里的一个常见模式。意思是当前 Agent 主动把控制权交给另一个 Agent。
# LangChain handoffs 文档里，handoff 可以通过工具返回 Command 来更新状态并改变下一步；多个 agent 作为不同 graph node 时，也可以通过 Command(goto=..., graph=Command.PARENT) 从子图切回父图并路由到另一个 agent。

# 演示 Command Handoff。
# support_agent 如果发现问题和价格购买有关，就不自己处理。它直接：goto="sales_agent"，这就是 handoff。

# 代码演示了 LangGraph 中使用 Command 动态交接任务的方式：
# 1. support_agent 检查用户问题。如果包含“购买”或“价格”，就把任务交给 sales_agent；否则直接交给 answer_agent。
# 2. sales_agent 生成销售类回答，并保存到 report_result。
# 3. answer_agent 从 report_result 读取内容，设置 final_answer 并标记工作流完成。



def support_agent(
    state: MultiAgentState,
) -> Command[Literal["sales_agent", "answer_agent"]]:
    """判断问题类型，并将执行流程交给销售节点或回答节点。"""
    question = state["user_question"]

    # 购买或价格问题交给 sales_agent 处理。
    if "购买" in question or "价格" in question:
        return Command(
            # update 保存本节点对共享状态的更新。
            update={
                "current_agent": "support_agent",
                "active_agent": "sales_agent",
                "logs": ["support_agent：发现是购买/价格问题，handoff 给 sales_agent"],
                "agent_trace": [
                    {
                        "agent_name": "support_agent",
                        "input_summary": question,
                        "output_summary": "需要销售 Agent 处理",
                        "next_agent": "sales_agent",
                        "reason": "用户问题和购买价格相关",
                    }
                ],
            },
            # goto 指定下一个执行的节点。
            goto="sales_agent",
        )

    # 其他问题由支持节点准备回复，再交给 answer_agent 输出。
    return Command(
        update={
            "current_agent": "support_agent",
            "active_agent": "answer_agent",
            "report_result": {
                "agent_name": "support_agent",
                "success": True,
                "content": "这是售后支持问题，我可以直接处理。",
                "data": {},
                "confidence": 0.9,
            },
            "logs": ["support_agent：售后问题，直接交给 answer_agent"],
        },
        goto="answer_agent",
    )


def sales_agent(state: MultiAgentState) -> dict:
    """生成销售类问题的回答，并保存到 report_result。"""
    content = "这是销售问题，我可以介绍套餐价格和购买流程。"

    return {
        "current_agent": "sales_agent",
        "report_result": {
            "agent_name": "sales_agent",
            "success": True,
            "content": content,
            "data": {},
            "confidence": 0.9,
        },
        "logs": ["sales_agent：完成销售回答"],
    }


def answer_agent(state: MultiAgentState) -> dict:
    """读取 report_result，并将其内容设置为最终答案。"""
    report = state["report_result"] or {}

    return {
        "current_agent": "answer_agent",
        "final_answer": report.get("content", ""),
        "is_finished": True,
        "logs": ["answer_agent：最终回答完成"],
    }


def build_graph():
    """创建并编译支持动态 handoff 的工作流。"""
    graph = StateGraph(MultiAgentState)

    # 注册支持、销售和最终回答节点。
    graph.add_node("support_agent", support_agent)
    graph.add_node("sales_agent", sales_agent)
    graph.add_node("answer_agent", answer_agent)

    # 工作流从 support_agent 开始。
    graph.add_edge(START, "support_agent")

    # 销售节点完成后交给 answer_agent；回答节点执行后结束。
    graph.add_edge("sales_agent", "answer_agent")
    graph.add_edge("answer_agent", END)

    # support_agent 通过 Command 的 goto 字段直接选择后续节点，
    # 因此这里不需要为它单独添加固定边或条件边。
    return graph.compile()


def main():
    """运行售后问题和销售问题示例，并打印处理结果。"""
    app = build_graph()

    questions = [
        "我的订单售后怎么处理？",
        "这个课程价格是多少，怎么买？",
    ]

    for question in questions:
        # 每个问题都使用独立的初始状态运行工作流。
        result = app.invoke(
            create_initial_multi_agent_state(question)
        )

        print("question:", question)
        print("active_agent:", result["active_agent"])
        print("final_answer:", result["final_answer"])
        print("logs:", result["logs"])
        print("=" * 80)


# 直接运行本文件时执行示例；作为模块导入时不自动运行。
if __name__ == "__main__":
    main()