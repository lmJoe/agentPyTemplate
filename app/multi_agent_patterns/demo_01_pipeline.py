from app.multi_agent_patterns.service import multi_agent_patterns_service

# Pipeline


def main():
    result = multi_agent_patterns_service.run_pattern(
        pattern="pipeline",
        user_goal="帮我生成一份企业 AI Agent 架构分析报告。",
    )

    print(result["final_answer"])
    print("=" * 100)
    print("trace:")
    for item in result["trace"]:
        print("-", item)


if __name__ == "__main__":
    main()