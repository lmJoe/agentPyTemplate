from typing import Literal

# 导入 LangGraph 的图结构、开始节点和结束节点标记。
from langgraph.graph import END, START, StateGraph

# 导入共享状态类型和初始状态创建函数。
from app.langgraph_multi_agent.schemas import (
    MultiAgentState,
    create_initial_multi_agent_state,
)

# Reviewer Loop 是非常常见的模式。
# 写作、代码生成、数据分析、报告生成都可以加 Reviewer。
# 但是一定要注意：
# 必须有 retry_count
# 必须有 max_retry
# 必须设置 recursion_limit
# 否则 Writer 和 Reviewer 可能一直循环。


# 代码实现了一个带有审核和重写循环的 LangGraph 工作流：
# 1. writer_agent 根据当前重试次数生成草稿。第一次生成较短内容，重写时生成更完整的内容。
# 2. reviewer_agent 检查回答长度。回答太短且还有重试机会时，会增加 retry_count 并判定不通过。
# 3. route_after_review 根据审核结果决定返回 writer_agent 重写，还是进入 finish_agent。
# 4. finish_agent 将最新草稿写入 final_answer，并将 is_finished 设为 True。



def writer_agent(state: MultiAgentState) -> dict:
    """根据当前重试次数生成回答草稿。"""
    retry_count = state["retry_count"]

    # 第一次生成较短的回答，用来演示审核不通过的情况。
    if retry_count == 0:
        content = "Multi-Agent 就是多个 Agent 一起干活。"
    else:
        # 重写时补充定义、协作机制和示例。
        content = (
            "LangGraph Multi-Agent 是把复杂任务拆给多个专职 Agent，"
            "通过共享 State、Node、Edge 和条件路由协作完成。"
            "比如 Planner 负责拆任务，Worker 负责执行，Reviewer 负责检查质量。"
        )

    return {
        "current_agent": "writer_agent",

        # 保存草稿及其元数据。
        "report_result": {
            "agent_name": "writer_agent",
            "success": True,
            "content": content,
            "data": {},
            # 重写后的回答置信度更高。
            "confidence": 0.7 if retry_count == 0 else 0.92,
        },

        # retry_count 从 0 开始，因此这里显示的是第几版回答。
        "logs": [f"writer_agent：生成第 {retry_count + 1} 版回答"],
    }


def reviewer_agent(state: MultiAgentState) -> dict:
    """检查回答长度；不符合要求时增加重试次数并要求重写。"""
    # 获取写作节点生成的草稿；结果缺失时用空字典兜底。
    report = state["report_result"] or {}
    content = report.get("content", "")

    # 回答过短且仍有可用重试次数时，审核不通过。
    if len(content) < 50 and state["retry_count"] < state["max_retry"]:
        return {
            "current_agent": "reviewer_agent",
            "review_result": {
                "agent_name": "reviewer_agent",
                "success": False,
                "content": "回答太短，需要补充定义、机制和例子。",
                "data": {
                    "passed": False,
                },
                "confidence": 0.9,
            },

            # 增加重试次数，下一轮 writer_agent 会据此生成更完整的回答。
            "retry_count": state["retry_count"] + 1,
            "logs": ["reviewer_agent：审核不通过，要求重写"],
        }

    # 回答达到要求，或重试次数已用完时，标记审核通过。
    return {
        "current_agent": "reviewer_agent",
        "review_result": {
            "agent_name": "reviewer_agent",
            "success": True,
            "content": "审核通过",
            "data": {
                "passed": True,
            },
            "confidence": 0.95,
        },
        "logs": ["reviewer_agent：审核通过"],
    }


def route_after_review(
    state: MultiAgentState,
) -> Literal["rewrite", "finish"]:
    """根据审核结果决定重写回答，还是结束工作流。"""
    review = state["review_result"] or {}
    data = review.get("data") or {}

    # 审核未通过且尚未超过最大重试次数时，回到 writer_agent 重写。
    if not data.get("passed") and state["retry_count"] <= state["max_retry"]:
        return "rewrite"

    # 其他情况进入最终输出节点。
    return "finish"


def finish_agent(state: MultiAgentState) -> dict:
    """将最新草稿设为最终答案，并标记工作流完成。"""
    report = state["report_result"] or {}

    return {
        "current_agent": "finish_agent",
        "final_answer": report.get("content", ""),
        "is_finished": True,
        "logs": ["finish_agent：输出最终结果"],
    }


def build_graph():
    """创建并编译带有审核和重写循环的工作流。"""
    graph = StateGraph(MultiAgentState)

    # 注册写作、审核和最终输出节点。
    graph.add_node("writer_agent", writer_agent)
    graph.add_node("reviewer_agent", reviewer_agent)
    graph.add_node("finish_agent", finish_agent)

    # 首先生成回答，再提交审核。
    graph.add_edge(START, "writer_agent")
    graph.add_edge("writer_agent", "reviewer_agent")

    # 审核后根据路由结果选择重写或完成。
    graph.add_conditional_edges(
        "reviewer_agent",
        route_after_review,
        {
            "rewrite": "writer_agent",
            "finish": "finish_agent",
        },
    )

    # 输出最终结果后结束工作流。
    graph.add_edge("finish_agent", END)

    return graph.compile()


def main():
    """运行回答生成与审核流程，并打印结果和日志。"""
    app = build_graph()

    result = app.invoke(
        create_initial_multi_agent_state(
            "解释 LangGraph Multi-Agent。"
        ),
        # 限制图中节点的总执行步数，避免意外的无限循环。
        config={
            "recursion_limit": 10
        },
    )

    print("final_answer:")
    print(result["final_answer"])

    print("=" * 80)
    print("retry_count:", result["retry_count"])

    print("=" * 80)
    print("review_result:")
    print(result["review_result"])

    print("=" * 80)
    print("logs:")
    for log in result["logs"]:
        print("-", log)


# 直接运行本文件时执行示例；作为模块导入时不自动运行。
if __name__ == "__main__":
    main()