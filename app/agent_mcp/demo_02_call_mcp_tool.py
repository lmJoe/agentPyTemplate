from dataclasses import asdict

from app.agent_mcp.mcp_client import LocalEnterpriseMCPClient

# 调用 MCP Tool

def main():
    client = LocalEnterpriseMCPClient()

    result = client.call_tool(
        tool_name="query_order_status",
        arguments={
            "order_id": "10001",
        },
        role="customer_service",
        user_id="u_10001",
        tenant_id="tenant_001",
    )

    print(asdict(result))


if __name__ == "__main__":
    main()