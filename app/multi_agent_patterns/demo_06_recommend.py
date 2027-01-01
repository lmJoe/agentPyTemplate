from app.multi_agent_patterns.service import multi_agent_patterns_service

# 模式推荐


def main():
    cases = [
        "帮我分析多个竞品的 AI Agent 平台能力。",
        "订单未发货可以退款吗？",
        "请评审一个企业 AI Agent 平台建设方案。",
        "帮我生成一份企业 Agent 架构报告。",
        "这是一个长任务，需要多个 Agent 写入中间产物。",
    ]

    for case in cases:
        result = multi_agent_patterns_service.recommend(case)
        print("user_goal:", case)
        print(result)
        print("=" * 100)


if __name__ == "__main__":
    main()