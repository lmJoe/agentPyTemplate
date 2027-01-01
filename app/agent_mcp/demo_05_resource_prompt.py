from app.agent_mcp.service import agent_mcp_service

# Resource + Prompt


def main():
    resource = agent_mcp_service.read_resource(
        uri="policy://refund",
        role="customer_service",
    )

    print("resource:")
    print(resource)

    print("=" * 120)

    prompt = agent_mcp_service.render_prompt(
        name="customer_service_reply",
        arguments={
            "question": "订单未发货可以退款吗？",
            "context": resource["content"],
        },
    )

    print("rendered prompt:")
    print(prompt)


if __name__ == "__main__":
    main()