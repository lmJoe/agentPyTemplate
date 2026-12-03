from typing import Literal

# 导入 LangGraph 的图结构、开始节点和结束节点标记。
from langgraph.graph import END, START, StateGraph

# 导入共享状态类型和初始状态创建函数。
from app.langgraph_multi_agent.schemas import (
    MultiAgentState,
    create_initial_multi_agent_state,
)

# Supervisor 路由
# Supervisor 不直接解决所有问题。它负责判断：
# 这是电商任务？
# 这是数据分析任务？
# 这是研究任务？
# 还是普通任务？
# 然后写入：next_agent
# 条件路由函数再根据 next_agent 把任务交给对应 Worker。
# 这就是 Supervisor + Worker 的基本结构。

# 代码搭建了一个带有 Supervisor 路由的 LangGraph 工作流：
# 1. supervisor_agent 根据问题中的关键词判断任务类型，并写入 task_type 和 next_agent。
# 2. route_by_supervisor 读取 next_agent，让 LangGraph 选择对应的 Worker 节点。
# 3. 四种 Worker 分别处理电商、数据分析、研究调研和普通问题，并设置最终答案。
# 4. 每个 Worker 执行后，工作流到达 END。



def supervisor_agent(state: MultiAgentState) -> dict:
    """根据用户问题判断任务类型，并选择要执行的 Worker Agent。"""
    question = state["user_question"]

    # 使用关键词进行简单分类，并据此选择后续 Agent。
    if "订单" in question or "退款" in question or "物流" in question:
        task_type = "ecommerce"
        next_agent = "ecommerce_agent"
    elif "数据" in question or "销售" in question or "分析" in question:
        task_type = "data_analysis"
        next_agent = "data_agent"
    elif "调研" in question or "趋势" in question:
        task_type = "research"
        next_agent = "research_agent"
    else:
        # 没有匹配到已知类别时，按普通问题处理。
        task_type = "general"
        next_agent = "general_agent"

    return {
        "current_agent": "supervisor_agent",
        "task_type": task_type,
        "next_agent": next_agent,

        # 记录分类结果和路由决策。
        "agent_trace": [
            {
                "agent_name": "supervisor_agent",
                "input_summary": question,
                "output_summary": f"task_type={task_type}",
                "next_agent": next_agent,
                "reason": "根据用户问题选择合适的 Worker Agent",
            }
        ],

        # 记录本次路由操作。
        "logs": [f"supervisor_agent：路由到 {next_agent}"],
    }


def route_by_supervisor(
    state: MultiAgentState,
) -> Literal[
    "ecommerce_agent",
    "data_agent",
    "research_agent",
    "general_agent",
]:
    """读取 supervisor_agent 选出的下一个节点，供条件边路由。"""
    # 类型检查器可能无法确认 next_agent 一定是 Literal 中的某个值，
    # 因此用 type: ignore 忽略该处的静态类型警告。
    return state["next_agent"]  # type: ignore[return-value]


def ecommerce_agent(state: MultiAgentState) -> dict:
    """处理电商类问题的示例节点。"""
    answer = "这是电商客服问题，应该交给订单、退款或物流 Agent 继续处理。"

    return {
        "final_answer": answer,
        "is_finished": True,
        "logs": ["ecommerce_agent：处理完成"],
    }


def data_agent(state: MultiAgentState) -> dict:
    """处理数据分析类问题的示例节点。"""
    answer = "这是数据分析问题，应该交给 SQL、Analysis、Report Agent 继续处理。"

    return {
        "final_answer": answer,
        "is_finished": True,
        "logs": ["data_agent：处理完成"],
    }


def research_agent(state: MultiAgentState) -> dict:
    """处理研究调研类问题的示例节点。"""
    answer = "这是研究调研问题，应该交给 Researcher 和 Writer Agent。"

    return {
        "final_answer": answer,
        "is_finished": True,
        "logs": ["research_agent：处理完成"],
    }


def general_agent(state: MultiAgentState) -> dict:
    """处理未归入其他类别的普通问题。"""
    answer = "这是普通问题，可以直接回答。"

    return {
        "final_answer": answer,
        "is_finished": True,
        "logs": ["general_agent：处理完成"],
    }


def build_graph():
    """创建并编译包含 supervisor 路由的工作流图。"""
    # 所有节点使用同一份 MultiAgentState 作为共享状态。
    graph = StateGraph(MultiAgentState)

    # 注册 supervisor 和各类 Worker 节点。
    graph.add_node("supervisor_agent", supervisor_agent)
    graph.add_node("ecommerce_agent", ecommerce_agent)
    graph.add_node("data_agent", data_agent)
    graph.add_node("research_agent", research_agent)
    graph.add_node("general_agent", general_agent)

    # 工作流从 supervisor 开始。
    graph.add_edge(START, "supervisor_agent")

    # supervisor 执行后，根据 route_by_supervisor 的返回值选择下一个节点。
    graph.add_conditional_edges(
        "supervisor_agent",
        route_by_supervisor,
        {
            "ecommerce_agent": "ecommerce_agent",
            "data_agent": "data_agent",
            "research_agent": "research_agent",
            "general_agent": "general_agent",
        },
    )

    # 每个 Worker 完成后都结束本次工作流。
    graph.add_edge("ecommerce_agent", END)
    graph.add_edge("data_agent", END)
    graph.add_edge("research_agent", END)
    graph.add_edge("general_agent", END)

    # 编译图定义，得到可调用的工作流应用。
    return graph.compile()


def main():
    """依次运行几条示例问题，并打印分类和处理结果。"""
    app = build_graph()

    # 准备涵盖电商、数据分析、研究和普通问题的示例。
    questions = [
        "我的订单 10002 可以退款吗？",
        "帮我分析最近 30 天销售数据。",
        "调研一下 AI Agent 平台趋势。",
        "你好，介绍一下 LangGraph。",
    ]

    for question in questions:
        # 为当前问题创建独立的初始状态，并运行工作流。
        result = app.invoke(
            create_initial_multi_agent_state(question)
        )

        # 输出问题、supervisor 的分类和路由结果，以及最终回答。
        print("question:", question)
        print("task_type:", result["task_type"])
        print("next_agent:", result["next_agent"])
        print("final_answer:", result["final_answer"])
        print("=" * 80)


# 直接运行本文件时执行示例；被导入时不自动运行。
if __name__ == "__main__":
    main()