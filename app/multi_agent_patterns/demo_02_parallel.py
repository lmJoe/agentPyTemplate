from app.multi_agent_patterns.service import multi_agent_patterns_service

# Parallel


def main():
    result = multi_agent_patterns_service.run_pattern(
        pattern="parallel",
        user_goal="帮我分析多个竞品的 AI Agent 平台能力。",
    )

    print(result["final_answer"])
    print("=" * 100)
    print("agent_outputs:")
    for output in result["agent_outputs"]:
        print(output["role"], output["summary"])


if __name__ == "__main__":
    main()