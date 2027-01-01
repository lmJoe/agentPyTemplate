from app.multi_agent_patterns.service import multi_agent_patterns_service

# Debate

def main():
    result = multi_agent_patterns_service.run_pattern(
        pattern="debate",
        user_goal="请评审一个企业 AI Agent 平台建设方案，重点看风险和投入产出。",
    )

    print(result["final_answer"])
    print("=" * 100)
    print("trace:")
    for item in result["trace"]:
        print("-", item)


if __name__ == "__main__":
    main()