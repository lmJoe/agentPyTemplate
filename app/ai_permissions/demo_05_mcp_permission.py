# 导入模块级 AI 权限服务实例。
from app.ai_permissions.service import ai_permission_service

# MCP 工具调用和 MCP 资源读取的权限检查。它分别检查客服查询订单状态、客服读取退款政策，以及管理员发起退款这三种情况。


def main():
    """演示 MCP 工具和资源的权限检查。"""

    # 创建客服和管理员的演示用户上下文。
    cs = ai_permission_service.demo_context("customer_service")
    admin = ai_permission_service.demo_context("admin")

    # 检查客服能否调用 MCP 订单状态查询工具。
    print("客服调用 MCP query_order_status:")
    print(
        ai_permission_service.check_mcp_tool_call(
            context=cs,                         # 当前用户：客服
            server_name="order-mcp-server",     # MCP 服务名
            tool_name="query_order_status",     # MCP 工具名
            arguments={"order_id": "10001"},    # 工具调用参数
        )
    )

    # 输出分隔线，方便区分结果。
    print("=" * 100)

    # 检查客服能否读取 MCP 退款政策资源。
    print("客服读取 MCP Resource policy://refund:")
    print(
        ai_permission_service.check_mcp_resource_read(
            context=cs,
            server_name="kb-mcp-server",     # MCP 服务名
            resource_uri="policy://refund",  # MCP 资源 URI
        )
    )

    print("=" * 100)

    # 检查管理员能否调用 MCP 退款工具。
    print("管理员调用 MCP refund_order:")
    print(
        ai_permission_service.check_mcp_tool_call(
            context=admin,                     # 当前用户：管理员
            server_name="order-mcp-server",
            tool_name="refund_order",          # MCP 退款工具
            arguments={
                "order_id": "10001",
                "reason": "用户申请退款",
            },
        )
    )


# 直接运行脚本时执行 main；被其他模块导入时不自动执行。
if __name__ == "__main__":
    main()