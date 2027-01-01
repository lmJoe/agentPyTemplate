from app.agent_mcp.service import agent_mcp_service

# Agent 路由 MCP Tool

def main():
    cases = [
        "帮我查一下订单 10001 到哪了",
        "订单未发货可以退款吗？",
        "帮我查一下手机号 13800000000 的客户信息",
        "你好，介绍一下 MCP 是什么",
    ]

    for case in cases:
        result = agent_mcp_service.run(
            user_request=case,
            user_id="u_10001",
            role="customer_service",
        )

        print("user_request:", case)
        print("status:", result["status"])
        print("intent:", result["intent"])
        print("selected_tool:", result["selected_tool"])
        print("final_answer:")
        print(result["final_answer"])
        print("trace:")
        for item in result["trace"]:
            print("-", item)
        print("=" * 120)


if __name__ == "__main__":
    main()