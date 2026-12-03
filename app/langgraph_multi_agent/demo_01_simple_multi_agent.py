# 导入 LangGraph 的图结构、开始节点和结束节点标记。
from langgraph.graph import END, START, StateGraph

# 导入多 Agent 工作流的状态类型及初始状态创建函数。
from app.langgraph_multi_agent.schemas import (
    MultiAgentState,
    create_initial_multi_agent_state,
)

# Planner
#  ↓
# Writer
#  ↓
# Reviewer

# 每个 Agent 都是一个 Node。
# 每个 Agent 都往 State 里写自己的结果。
# 最终 Reviewer 决定输出。
# 这就是多 Agent 最基础的形态。


# 用 LangGraph 搭建了一个按固定顺序运行的三节点工作流：
# 1. planner_agent：生成任务计划，并记录执行轨迹和日志。
# 2. writer_agent：生成回答草稿，将草稿保存到 report_result。
# 3. reviewer_agent：读取草稿，记录审核结果，并将草稿设为最终答案。
# build_graph() 负责注册节点并连接执行顺序，`main()` 则创建初始状态、运行编译后的工作流，并打印最终答案、计划和执行轨迹。



def planner_agent(state: MultiAgentState) -> dict:
    """拆解用户任务，生成执行计划。"""
    return {
        # 记录当前执行节点，供日志或后续调度使用。
        "current_agent": "planner_agent",

        # operator.add 会将这里的计划追加到 State 中已有的 plan 列表。
        "plan": [
            "理解用户问题",
            "生成回答草稿",
            "检查回答质量",
        ],

        # 记录本 Agent 的输入、输出、下一步和调度原因。
        "agent_trace": [
            {
                "agent_name": "planner_agent",
                "input_summary": state["user_question"],
                "output_summary": "已生成三步计划",
                "next_agent": "writer_agent",
                "reason": "计划完成后交给写作 Agent",
            }
        ],

        # 追加一条运行日志。
        "logs": ["planner_agent：完成任务拆解"],
    }


def writer_agent(state: MultiAgentState) -> dict:
    """根据计划生成回答草稿，并保存为报告结果。"""
    # 示例中使用固定文本模拟写作过程。
    draft = (
        "LangGraph Multi-Agent 可以理解成多个 Agent "
        "通过共享 State 和路由协作完成复杂任务。"
    )

    return {
        "current_agent": "writer_agent",

        # 将草稿和相关元数据保存到 report_result。
        "report_result": {
            "agent_name": "writer_agent",
            "success": True,
            "content": draft,
            "data": {},
            "confidence": 0.8,
        },

        "agent_trace": [
            {
                "agent_name": "writer_agent",
                "input_summary": "根据 planner 计划生成回答",
                "output_summary": draft,
                "next_agent": "reviewer_agent",
                "reason": "回答需要检查质量",
            }
        ],

        "logs": ["writer_agent：完成回答草稿"],
    }


def reviewer_agent(state: MultiAgentState) -> dict:
    """审核草稿，并将通过审核的内容设为最终答案。"""
    # 读取写作 Agent 保存的草稿。
    content = state["report_result"]["content"]

    return {
        "current_agent": "reviewer_agent",

        # 保存审核结果。这里的示例逻辑固定为审核通过。
        "review_result": {
            "agent_name": "reviewer_agent",
            "success": True,
            "content": "审核通过",
            "data": {
                "passed": True,
            },
            "confidence": 0.9,
        },

        # 将草稿作为最终答案，并标记工作流已完成。
        "final_answer": content,
        "is_finished": True,

        "agent_trace": [
            {
                "agent_name": "reviewer_agent",
                "input_summary": content,
                "output_summary": "审核通过",
                "next_agent": None,
                "reason": "结果质量达标",
            }
        ],

        "logs": ["reviewer_agent：审核通过"],
    }


def build_graph():
    """创建并编译 planner → writer → reviewer 的工作流图。"""
    # 指定图中所有节点共享的状态结构。
    graph = StateGraph(MultiAgentState)

    # 注册各个 Agent 函数，名称用于定义图的连接关系。
    graph.add_node("planner_agent", planner_agent)
    graph.add_node("writer_agent", writer_agent)
    graph.add_node("reviewer_agent", reviewer_agent)

    # 设置执行顺序：从 planner 开始，依次经过 writer 和 reviewer，
    # 最后到达 END 结束工作流。
    graph.add_edge(START, "planner_agent")
    graph.add_edge("planner_agent", "writer_agent")
    graph.add_edge("writer_agent", "reviewer_agent")
    graph.add_edge("reviewer_agent", END)

    # compile() 将图定义编译为可调用的工作流应用。
    return graph.compile()


def main():
    """运行工作流，并打印最终答案、计划和 Agent 执行轨迹。"""
    app = build_graph()

    # 创建初始状态并执行工作流。
    result = app.invoke(
        create_initial_multi_agent_state(
            "解释一下 LangGraph Multi-Agent。"
        )
    )

    # 打印审核通过后的最终答案。
    print("final_answer:")
    print(result["final_answer"])

    print("=" * 80)

    # 打印工作流计划。
    print("plan:")
    for item in result["plan"]:
        print("-", item)

    print("=" * 80)

    # 打印各 Agent 的执行记录。
    print("agent_trace:")
    for item in result["agent_trace"]:
        print(item)


# 只有直接运行这个 Python 文件时才执行 main()；
# 如果该文件被其他模块导入，则不会自动启动工作流。
if __name__ == "__main__":
    main()