from app.multi_agent_intro.service import multi_agent_intro_service


def main():
    result = multi_agent_intro_service.run(
        user_goal=(
            "帮我分析最近 3 个月销售数据，找出收入下降原因，"
            "并输出一份经营分析报告，说明为什么这个任务适合 Multi-Agent。"
        ),
        enable_review=True,
    )

    print("user_goal:")
    print(result["user_goal"])

    print("=" * 100)
    print("tasks:")
    for task in result["tasks"]:
        print(task["title"], task["assigned_role"], task["status"])

    print("=" * 100)
    print("worker_results:")
    for item in result["worker_results"]:
        print(item["agent_role"], item["summary"])

    print("=" * 100)
    print("review:")
    print(result["review"])

    print("=" * 100)
    print("trace:")
    for item in result["trace"]:
        print("-", item)

    print("=" * 100)
    print("final_answer:")
    print(result["final_answer"])


if __name__ == "__main__":
    main()