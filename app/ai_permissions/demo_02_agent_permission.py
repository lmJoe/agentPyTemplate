# 导入模块级 AI 权限服务实例。
from app.ai_permissions.service import ai_permission_service

# agent权限
# 演示了客服和财务用户访问不同智能体时的权限检查结果。每次检查还会通过 ai_permission_service 记录一条审计事件。

def main():
    """演示不同角色访问智能体时的权限判断。"""

    # 创建客服和财务人员的演示用户上下文。
    cs = ai_permission_service.demo_context("customer_service")
    finance = ai_permission_service.demo_context("finance")

    # 客服尝试使用客服智能体。
    print("客服访问 customer_service_agent:")
    print(ai_permission_service.check_agent_access(cs, "customer_service_agent"))

    # 输出分隔线，方便区分结果。
    print("=" * 100)

    # 客服尝试使用财务智能体。
    print("客服访问 finance_agent:")
    print(ai_permission_service.check_agent_access(cs, "finance_agent"))

    print("=" * 100)

    # 财务人员尝试使用财务智能体。
    print("财务访问 finance_agent:")
    print(ai_permission_service.check_agent_access(finance, "finance_agent"))


# 直接运行脚本时执行 main；被其他模块导入时不自动执行。
if __name__ == "__main__":
    main()