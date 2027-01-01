from app.ai_permissions.schemas import (
    AgentAccessPolicy,          # 智能体访问策略模型
    KnowledgeBaseAccessPolicy,  # 知识库访问策略模型
    MCPAccessPolicy,            # MCP 访问策略模型
    RiskLevel,                  # 风险等级枚举
    ToolAccessPolicy,           # 普通工具访问策略模型
)


# 智能体访问策略。
# 每项指定一个智能体，以及配置中允许访问它的角色。
AGENT_POLICIES = [
    AgentAccessPolicy(
        agent_id="customer_service_agent",  # 客服智能体
        allowed_roles=["customer_service", "admin"],  # 客服或管理员
    ),
    AgentAccessPolicy(
        agent_id="finance_agent",  # 财务智能体
        allowed_roles=["finance", "admin"],  # 财务人员或管理员
    ),
    AgentAccessPolicy(
        agent_id="hr_agent",  # 人力资源智能体
        allowed_roles=["hr", "admin"],  # 人力资源人员或管理员
    ),
]


# 知识库访问策略。
# 每项指定知识库、允许访问的角色和策略中的最高敏感级别。
KB_POLICIES = [
    KnowledgeBaseAccessPolicy(
        knowledge_base_id="kb_customer_service",  # 客服知识库
        allowed_roles=["customer_service", "admin"],
        max_sensitivity_level=2,  # 策略设置的最高敏感级别为 2
    ),
    KnowledgeBaseAccessPolicy(
        knowledge_base_id="kb_finance",  # 财务知识库
        allowed_roles=["finance", "admin"],
        max_sensitivity_level=4,  # 策略设置的最高敏感级别为 4
    ),
    KnowledgeBaseAccessPolicy(
        knowledge_base_id="kb_hr",  # 人力资源知识库
        allowed_roles=["hr", "admin"],
        max_sensitivity_level=4,  # 策略设置的最高敏感级别为 4
    ),
]


# 普通工具访问策略。
# 每项配置允许的角色、所需权限、风险等级和审批要求。
TOOL_POLICIES = [
    ToolAccessPolicy(
        tool_name="query_order",  # 查询订单
        allowed_roles=["customer_service", "admin"],
        required_permissions=["tool.query_order.call"],  # 调用所需权限
        risk_level=RiskLevel.LOW,  # 低风险
        read_only=True,            # 只读操作
        requires_approval=False,   # 无须审批
    ),
    ToolAccessPolicy(
        tool_name="refund_order",  # 订单退款
        allowed_roles=["admin"],    # 配置为仅管理员使用
        required_permissions=["tool.refund_order.call"],
        risk_level=RiskLevel.HIGH,  # 高风险
        read_only=False,            # 非只读操作
        requires_approval=True,     # 需要审批
    ),
    ToolAccessPolicy(
        tool_name="send_email",  # 发送邮件
        allowed_roles=["admin", "manager"],  # 管理员或经理
        required_permissions=["tool.send_email.call"],
        risk_level=RiskLevel.HIGH,  # 高风险
        read_only=False,            # 非只读操作
        requires_approval=True,     # 需要审批
    ),
]


# MCP 访问策略。
# 每项通过服务名和工具名，或服务名和资源 URI，描述目标。
MCP_POLICIES = [
    MCPAccessPolicy(
        server_name="order-mcp-server",  # 订单 MCP 服务
        tool_name="query_order_status",   # 查询订单状态的 MCP 工具
        resource_uri=None,                # 此条配置针对工具，不指定资源 URI
        allowed_roles=["customer_service", "admin"],
        required_permissions=["mcp.order.query_order_status.call"],
        risk_level=RiskLevel.LOW,  # 低风险
        requires_approval=False,   # 无须审批
    ),
    MCPAccessPolicy(
        server_name="order-mcp-server",  # 订单 MCP 服务
        tool_name="refund_order",         # 退款 MCP 工具
        resource_uri=None,
        allowed_roles=["admin"],          # 配置为仅管理员使用
        required_permissions=["mcp.order.refund_order.call"],
        risk_level=RiskLevel.HIGH,  # 高风险
        requires_approval=True,     # 需要审批
    ),
    MCPAccessPolicy(
        server_name="kb-mcp-server",    # 知识库 MCP 服务
        tool_name=None,                 # 此条配置针对资源，不指定工具
        resource_uri="policy://refund", # 退款政策资源 URI
        allowed_roles=["customer_service", "admin"],
        required_permissions=["mcp.kb.policy_refund.read"],
        risk_level=RiskLevel.LOW,  # 低风险
        requires_approval=False,   # 无须审批
    ),
]