from app.multi_agent_patterns.service import multi_agent_patterns_service


# Handoff

def main():
    cases = [
        "订单未发货可以退款吗？",
        "我的快递 7 天没更新怎么办？",
        "你好，帮我看一下普通客服问题。",
    ]

    for case in cases:
        result = multi_agent_patterns_service.run_pattern(
            pattern="handoff",
            user_goal=case,
        )

        print("user_goal:", case)
        print(result["final_answer"])
        print("trace:")
        for item in result["trace"]:
            print("-", item)
        print("=" * 120)


if __name__ == "__main__":
    main()