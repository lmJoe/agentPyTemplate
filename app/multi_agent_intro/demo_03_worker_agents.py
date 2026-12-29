# 将 dataclass 对象递归转换为字典，方便查看结果
from dataclasses import asdict

# 导入三个工作智能体
from app.multi_agent_intro.agents import (
    DataAnalystAgent,  # 数据分析智能体
    ResearchAgent,     # 调研智能体
    WriterAgent,       # 写作智能体
)

# 导入智能体角色枚举和任务数据模型
from app.multi_agent_intro.schemas import AgentRole, MultiAgentTask


# 工作智能体演示
def main():
    # 给每个智能体提供的相同上下文。
    # 这里保存用户希望了解的问题。
    context = "用户想了解 Multi-Agent 为什么出现，以及它如何解决复杂任务分工问题。"

    # 创建三个子任务。
    # 每个任务分别指定编号、标题、描述和负责的角色。
    tasks = [
        MultiAgentTask(
            task_id="task_research",  # 调研任务编号
            title="背景资料整理",
            description="整理 Multi-Agent 出现的原因。",
            assigned_role=AgentRole.RESEARCHER,  # 分配给调研角色
        ),
        MultiAgentTask(
            task_id="task_data",  # 数据分析任务编号
            title="数据分析思路",
            description="整理复杂数据分析任务为什么适合 Multi-Agent。",
            assigned_role=AgentRole.DATA_ANALYST,  # 分配给数据分析角色
        ),
        MultiAgentTask(
            task_id="task_writer",  # 写作任务编号
            title="报告写作",
            description="生成报告草稿。",
            assigned_role=AgentRole.WRITER,  # 分配给写作角色
        ),
    ]

    # 按照 tasks 中的任务顺序创建智能体实例。
    # 本示例依靠两个列表的位置进行配对。
    workers = [
        ResearchAgent(),
        DataAnalystAgent(),
        WriterAgent(),
    ]

    # zip() 同时从两个列表中各取一个元素进行配对。
    #
    # 第一次：ResearchAgent    + 调研任务
    # 第二次：DataAnalystAgent + 数据分析任务
    # 第三次：WriterAgent      + 写作任务
    for worker, task in zip(workers, tasks):
        # 调用当前智能体的 run() 方法。
        # task 指明任务，context 提供参考上下文。
        result = worker.run(
            task=task,
            context=context,
        )

        # WorkerAgentResult 是 dataclass。
        # asdict() 将它转换为字典，然后打印。
        print(asdict(result))

        # 打印 100 个等号，分隔不同智能体的输出。
        print("=" * 100)


# 直接运行本文件时，__name__ 的值为 "__main__"，
# 此时执行 main()。被其他模块导入时不会自动执行 main()。
if __name__ == "__main__":
    main()