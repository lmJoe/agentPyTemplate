# 导入模块级 AI 权限服务实例。
from app.ai_permissions.service import ai_permission_service

# 演示了 RAG 检索结果的权限过滤：同一组文本分块分别交给客服和财务用户过滤，观察各自能够看到哪些内容。

def main():
    """演示不同用户看到的 RAG 文本分块。"""

    # 模拟检索到的三个文本分块。
    chunks = [
        {
            "chunk_id": "chunk_001",
            "tenant_id": "tenant_001",                 # 所属租户
            "knowledge_base_id": "kb_customer_service",  # 所属知识库
            "content": "售后退款规则",
            "department_id": "service",                # 所属部门
            "sensitivity_level": 2,                    # 敏感级别
            "visibility": "department",                # 部门可见
        },
        {
            "chunk_id": "chunk_002",
            "tenant_id": "tenant_001",
            "knowledge_base_id": "kb_finance",
            "content": "公司财务预算",
            "department_id": "finance",
            "sensitivity_level": 4,
            "visibility": "department",
        },
        {
            "chunk_id": "chunk_003",
            "tenant_id": "tenant_002",  # 与演示用户不属于同一租户
            "knowledge_base_id": "kb_customer_service",
            "content": "其他租户数据",
            "department_id": "service",
            "sensitivity_level": 1,
            "visibility": "department",
        },
    ]

    # 创建客服和财务人员的演示用户上下文。
    cs = ai_permission_service.demo_context("customer_service")
    finance = ai_permission_service.demo_context("finance")

    # 根据客服的租户、知识库策略、敏感级别和部门过滤分块。
    print("客服可检索 chunks:")
    print(ai_permission_service.filter_rag_chunks(cs, chunks))

    # 输出分隔线，方便区分两个用户的结果。
    print("=" * 100)

    # 使用财务人员的上下文过滤同一组分块。
    print("财务可检索 chunks:")
    print(ai_permission_service.filter_rag_chunks(finance, chunks))


# 直接运行脚本时执行 main；被其他模块导入时不自动执行。
if __name__ == "__main__":
    main()