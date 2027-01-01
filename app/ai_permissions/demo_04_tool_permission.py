# 导入模块级 AI 权限服务实例。
from app.ai_permissions.service import ai_permission_service

# 演示了客服和管理员调用普通工具时的权限检查。根据前面的策略，查询订单可以直接通过，退款则只允许符合条件的管理员发起，并且需要审批。

def main():
    """演示不同用户调用订单工具时的权限检查。"""

    # 创建客服和管理员的演示用户上下文。
    cs = ai_permission_service.demo_context("customer_service")
    admin = ai_permission_service.demo_context("admin")

    # 客服尝试调用订单查询工具。
    print("客服调用 query_order:")
    print(
        ai_permission_service.check_tool_call(
            context=cs,                        # 当前用户：客服
            tool_name="query_order",            # 工具：查询订单
            arguments={"order_id": "10001"},    # 传给工具的参数
        )
    )

    # 输出分隔线，方便区分检查结果。
    print("=" * 100)

    # 客服尝试调用退款工具。
    print("客服调用 refund_order:")
    print(
        ai_permission_service.check_tool_call(
            context=cs,
            tool_name="refund_order",  # 工具：订单退款
            arguments={
                "order_id": "10001",
                "reason": "用户申请",
            },
        )
    )

    print("=" * 100)

    # 管理员尝试调用退款工具。
    print("管理员调用 refund_order:")
    print(
        ai_permission_service.check_tool_call(
            context=admin,
            tool_name="refund_order",
            arguments={
                "order_id": "10001",
                "reason": "用户申请",
            },
        )
    )


# 直接运行脚本时执行 main；被其他模块导入时不自动执行。
if __name__ == "__main__":
    main()