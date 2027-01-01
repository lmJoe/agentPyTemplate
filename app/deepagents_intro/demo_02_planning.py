# 从 deep_agent 模块导入教学版 DeepAgent
from app.deepagents_intro.deep_agent import TeachingDeepAgent


def main():
    # 创建 DeepAgent 实例。
    # 初始化时会同时创建工作区，以及调研、分析、写作三个子 Agent。
    agent = TeachingDeepAgent()

    # 根据用户需求创建任务对象。
    # 此时会生成唯一的 task_id，并设置任务目标、原始请求和工作区路径。
    task = agent.create_task(
        "帮我调研一下 AI Agent 平台竞品，并输出一份结构化报告。"
    )

    # 根据任务生成 Todo 待办列表。
    # 这里只是规划步骤，尚未真正执行调研、分析或生成报告。
    todos = agent.plan(task)

    # 输出任务的唯一标识
    print("task_id:", task.task_id)

    # 输出任务总体目标
    print("goal:", task.goal)

    # 输出分隔线，便于阅读终端内容
    print("=" * 80)

    # 遍历并输出每一项待办任务的信息
    for todo in todos:
        # todo_id：待办项编号
        # todo.status.value：待办状态，例如 pending、doing、done
        # todo.title：待办事项标题
        print(todo.todo_id, todo.status.value, todo.title)


# 仅在直接执行当前 Python 文件时调用 main()
# 若该文件被其他模块导入，则不会自动执行。
if __name__ == "__main__":
    main()