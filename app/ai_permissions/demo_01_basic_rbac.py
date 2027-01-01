from app.ai_permissions.service import ai_permission_service

# 是一个简单的演示脚本：它调用前面的权限服务，分别创建客服和管理员的演示用户上下文，然后打印出来
# 运行后，输出会包含两个 UserContext 对象。根据前面的配置，客服账户拥有客服角色和部分查询权限；管理员账户拥有管理员角色、多个部门以及更高的敏感级别上限。

def main():
    cs = ai_permission_service.demo_context("customer_service")
    admin = ai_permission_service.demo_context("admin")

    print("customer_service:")
    print(cs)

    print("=" * 100)

    print("admin:")
    print(admin)


if __name__ == "__main__":
    main()