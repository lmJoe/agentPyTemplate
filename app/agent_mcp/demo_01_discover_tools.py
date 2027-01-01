from app.agent_mcp.service import agent_mcp_service

# 发现 MCP Tools

def main():
    print("customer_service tools:")
    for tool in agent_mcp_service.list_tools("customer_service"):
        print(tool)

    print("=" * 100)

    print("admin tools:")
    for tool in agent_mcp_service.list_tools("admin"):
        print(tool)


if __name__ == "__main__":
    main()