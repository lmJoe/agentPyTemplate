from dataclasses import asdict

from app.multi_agent_intro.task_decomposer import MultiAgentTaskDecomposer

# 任务拆解


def main():
    decomposer = MultiAgentTaskDecomposer()

    tasks = decomposer.decompose(
        "帮我分析最近 3 个月销售数据，找出收入下降原因，并输出经营分析报告。"
    )

    for task in tasks:
        print(asdict(task))


if __name__ == "__main__":
    main()