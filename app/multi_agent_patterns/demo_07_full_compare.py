from app.multi_agent_patterns.service import multi_agent_patterns_service
# 完整对比

def main():
    user_goal = "帮我分析企业 AI Agent 平台方案，要求有研究、数据分析、风险和报告。"

    results = multi_agent_patterns_service.compare_all(user_goal)

    for pattern, result in results.items():
        print("pattern:", pattern)
        print("trace:")
        for item in result["trace"]:
            print("-", item)
        print("final_answer preview:")
        print(result["final_answer"][:500])
        print("=" * 120)


if __name__ == "__main__":
    main()