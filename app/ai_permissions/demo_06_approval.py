# 导入模块级 AI 权限服务实例。
from app.ai_permissions.service import ai_permission_service

# 演示了一个基础审批流程：管理员请求调用退款工具，服务创建审批请求，然后将该请求标记为通过，最后打印当前保存的审批记录。


def main():
    """演示退款工具的审批请求创建和审批通过流程。"""

    # 创建管理员演示用户上下文。
    admin = ai_permission_service.demo_context("admin")

    # 检查管理员调用退款工具的权限。
    result = ai_permission_service.check_tool_call(
        context=admin,
        tool_name="refund_order",
        arguments={
            "order_id": "10001",
            "reason": "用户申请退款",
        },
    )

    # 打印首次检查结果。
    # 根据前面的策略，退款操作需要审批，结果中会包含审批请求。
    print("第一次检查:")
    print(result)

    # 从检查结果中取出审批信息及其 ID。
    approval = result.get("approval")
    approval_id = approval["approval_id"]

    # 输出分隔线。
    print("=" * 100)

    # 将该审批请求标记为通过，并记录审批人 ID。
    print("审批通过:")
    print(
        ai_permission_service.approve(
            approval_id=approval_id,
            approved_by="manager_001",
        )
    )

    print("=" * 100)

    # 列出当前审批服务实例中保存的全部审批请求。
    print("所有审批:")
    print(ai_permission_service.list_approvals())


# 直接运行脚本时执行 main；被其他模块导入时不自动执行。
if __name__ == "__main__":
    main()