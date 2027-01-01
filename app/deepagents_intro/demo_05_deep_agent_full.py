# 导入教学版 DeepAgent
from app.deepagents_intro.deep_agent import TeachingDeepAgent


# 代码调用过程
# 用户需求
#   → 创建任务
#   → 生成 Todo
#   → 调研竞品
#   → 分析趋势
#   → 撰写报告
#   → 检查报告
#   → 保存文件并返回最终结果

# result 中主要包含：
# - task_id：本次任务的唯一编号。
# - goal：任务总体目标。
# - trace：执行过程中的关键步骤记录。
# - todos：所有待办事项及其状态、结果。
# - workspace_files：工作区中生成的文件列表。
# - final_answer：最终的 Markdown 调研报告。
# 执行后，data/deep_agent_workspace_full 一般会保存 todos.md、research_notes.md、analysis_notes.md、draft_report.md、review_notes.md 和 final_report.md 等文件。

def main():
    # 创建 DeepAgent，并指定本次任务的工作区目录。
    # 任务过程中的 Todo、调研资料、分析结果和最终报告都会保存到该目录。
    agent = TeachingDeepAgent(
        workspace_dir="data/deep_agent_workspace_full"
    )

    # 执行完整的多 Agent 调研流程：
    # 创建任务 → 规划 Todo → 调研 → 分析 → 写报告 → 检查 → 输出最终结果
    result = agent.run(
        "帮我调研一下 AI Agent 平台竞品，并输出一份结构化报告。"
    )

    # 输出任务唯一 ID
    print("task_id:", result.task_id)

    # 输出任务总体目标
    print("goal:", result.goal)

    print("=" * 80)

    # 输出执行轨迹，便于了解 Agent 按什么顺序完成任务
    print("trace:")
    for item in result.trace:
        print("-", item)

    print("=" * 80)

    # 输出每个 Todo 的编号、状态、标题和执行结果
    print("todos:")
    for todo in result.todos:
        print(
            todo.todo_id,
            todo.status.value,
            todo.title,
            todo.result,
        )

    print("=" * 80)

    # 输出工作区中生成的文件列表
    print("workspace_files:")
    for file in result.workspace_files:
        print("-", file)

    print("=" * 80)

    # 输出最终生成的结构化调研报告
    print("final_answer:")
    print(result.final_answer)


# 仅在直接运行当前文件时调用 main()
# 被其他模块导入时不会自动执行。
if __name__ == "__main__":
    main()