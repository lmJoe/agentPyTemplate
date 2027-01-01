# 导入模块级 AI 权限服务实例。
from app.ai_permissions.service import ai_permission_service

# 前面的几个功能组合成一个完整演示：使用客服账户检查智能体权限、过滤 RAG 文本分块、检查工具与 MCP 资源权限，最后查看审计记录。
# 根据前面给出的演示用户和策略，预期结果如下：
# | 步骤 | 预期结果 |
# |---|---|
# | 智能体权限 | 允许使用 `customer_service_agent` |
# | RAG 分块过滤 | 保留客服知识库的 `chunk_001`，过滤财务知识库的 `chunk_002` |
# | 工具权限 | 允许调用 `query_order` |
# | MCP 资源权限 | 允许读取 `policy://refund` |
# | 审计查询 | 输出当前记录器中保存的审计事件 |

def main():
    """演示客服用户的权限检查、RAG 过滤和审计查询。"""

    # 创建客服演示用户上下文。
    context = ai_permission_service.demo_context("customer_service")

    # 1. 检查客服是否可以使用客服智能体。
    print("1. 检查 Agent 权限")
    print(
        ai_permission_service.check_agent_access(
            context,
            "customer_service_agent",
        )
    )

    print("=" * 100)

    # 2. 模拟检索得到的文本分块。
    print("2. RAG Chunk 权限过滤")
    chunks = [
        {
            "chunk_id": "chunk_001",
            "tenant_id": "tenant_001",                    # 所属租户
            "knowledge_base_id": "kb_customer_service",  # 客服知识库
            "content": "客服退款规则",
            "department_id": "service",                  # 客服部门
            "sensitivity_level": 2,                      # 敏感级别
            "visibility": "department",                  # 部门可见
        },
        {
            "chunk_id": "chunk_002",
            "tenant_id": "tenant_001",
            "knowledge_base_id": "kb_finance",  # 财务知识库
            "content": "财务预算数据",
            "department_id": "finance",         # 财务部门
            "sensitivity_level": 4,
            "visibility": "department",
        },
    ]

    # 根据客服上下文过滤分块，并打印过滤结果。
    print(ai_permission_service.filter_rag_chunks(context, chunks))

    print("=" * 100)

    # 3. 检查客服是否可以调用订单查询工具。
    print("3. Tool 权限")
    print(
        ai_permission_service.check_tool_call(
            context=context,
            tool_name="query_order",
            arguments={"order_id": "10001"},
        )
    )

    print("=" * 100)

    # 4. 检查客服是否可以读取 MCP 退款政策资源。
    print("4. MCP Resource 权限")
    print(
        ai_permission_service.check_mcp_resource_read(
            context=context,
            server_name="kb-mcp-server",
            resource_uri="policy://refund",
        )
    )

    print("=" * 100)

    # 5. 获取并逐条打印当前审计记录器中的事件。
    print("5. Audit Events")
    for event in ai_permission_service.list_audit_events():
        print(event)


# 直接运行脚本时执行 main；被其他模块导入时不自动执行。
if __name__ == "__main__":
    main()