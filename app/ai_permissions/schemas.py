from dataclasses import dataclass, field
from enum import Enum
from typing import Any

# 定义了一组用于权限控制、审批和审计的数据结构。它描述了“谁访问什么资源、执行什么操作、权限判断结果是什么”，但本身还没有实现权限判断、审批流程或审计持久化。

# 访问主体类型：表示是谁发起或拥有访问权限。
class SubjectType(str, Enum):
    USER = "user"                  # 用户
    ROLE = "role"                  # 角色
    DEPARTMENT = "department"      # 部门


# 资源类型：表示系统中需要进行权限控制的对象。
class ResourceType(str, Enum):
    AGENT = "agent"                    # 智能体
    KNOWLEDGE_BASE = "knowledge_base"  # 知识库
    DOCUMENT = "document"              # 文档
    CHUNK = "chunk"                    # 文档分块
    TOOL = "tool"                      # 工具
    MCP_SERVER = "mcp_server"          # MCP 服务
    MCP_TOOL = "mcp_tool"              # MCP 工具
    MCP_RESOURCE = "mcp_resource"      # MCP 资源
    MEMORY = "memory"                  # 记忆数据


# 权限检查的决策结果。
class PermissionDecision(str, Enum):
    ALLOW = "allow"                  # 允许访问
    DENY = "deny"                    # 拒绝访问
    NEED_APPROVAL = "need_approval"  # 需要审批


# 操作的风险等级。
class RiskLevel(str, Enum):
    LOW = "low"        # 低风险
    MEDIUM = "medium"  # 中风险
    HIGH = "high"      # 高风险


@dataclass
class UserContext:
    """当前用户的身份和权限上下文。"""

    tenant_id: str      # 用户所属租户 ID
    user_id: str        # 用户 ID
    roles: list[str]    # 用户拥有的角色

    # 使用 default_factory 为每个实例创建独立的列表。
    departments: list[str] = field(default_factory=list)  # 用户所属部门
    permissions: list[str] = field(default_factory=list)  # 用户拥有的权限标识
    max_sensitivity_level: int = 1  # 用户允许访问的最高敏感级别


@dataclass
class ResourceRef:
    """需要访问的资源及其基本属性。"""

    resource_type: ResourceType  # 资源类型
    resource_id: str             # 资源 ID
    tenant_id: str               # 资源所属租户 ID

    owner_user_id: str | None = None  # 资源所有者 ID，可为空
    department_id: str | None = None  # 资源所属部门 ID，可为空
    sensitivity_level: int = 1        # 资源敏感级别
    metadata: dict[str, Any] = field(default_factory=dict)  # 资源的扩展信息


@dataclass
class PermissionCheckRequest:
    """一次权限检查的输入。"""

    context: UserContext    # 发起操作的用户上下文
    resource: ResourceRef   # 要访问的资源
    action: str             # 操作名称，例如 read、write、execute
    arguments: dict[str, Any] = field(default_factory=dict)  # 操作参数


@dataclass
class PermissionCheckResult:
    """一次权限检查的结果。"""

    decision: PermissionDecision  # 决策：允许、拒绝或需要审批
    allowed: bool                 # 是否允许直接执行
    reason: str                   # 决策原因

    required_approval: bool = False      # 是否需要审批
    matched_policy: str | None = None    # 匹配到的策略标识，可为空


@dataclass
class AgentAccessPolicy:
    """智能体的访问策略。"""

    agent_id: str             # 智能体 ID
    allowed_roles: list[str]  # 允许访问的角色

    allowed_users: list[str] = field(default_factory=list)        # 允许访问的用户
    allowed_departments: list[str] = field(default_factory=list)  # 允许访问的部门


@dataclass
class KnowledgeBaseAccessPolicy:
    """知识库的访问策略。"""

    knowledge_base_id: str    # 知识库 ID
    allowed_roles: list[str]  # 允许访问的角色

    allowed_users: list[str] = field(default_factory=list)        # 允许访问的用户
    allowed_departments: list[str] = field(default_factory=list)  # 允许访问的部门
    max_sensitivity_level: int = 1  # 策略中定义的最高敏感级别


@dataclass
class ToolAccessPolicy:
    """普通工具的访问策略。"""

    tool_name: str                   # 工具名称
    allowed_roles: list[str]         # 允许使用该工具的角色
    required_permissions: list[str]  # 使用该工具所需的权限标识

    risk_level: RiskLevel = RiskLevel.LOW  # 工具操作的风险等级
    read_only: bool = True                 # 是否为只读工具
    requires_approval: bool = False        # 使用前是否需要审批


@dataclass
class MCPAccessPolicy:
    """MCP 服务、工具或资源的访问策略。"""

    server_name: str                 # MCP 服务名称
    tool_name: str | None            # MCP 工具名称，可为空
    resource_uri: str | None         # MCP 资源 URI，可为空
    allowed_roles: list[str]         # 允许访问的角色
    required_permissions: list[str]   # 所需的权限标识

    risk_level: RiskLevel = RiskLevel.LOW  # 操作的风险等级
    requires_approval: bool = False        # 是否需要审批


@dataclass
class ApprovalRequest:
    """需要人工或其他审批流程处理的请求。"""

    approval_id: str              # 审批请求 ID
    tenant_id: str                # 所属租户 ID
    requester_user_id: str        # 发起请求的用户 ID
    resource_type: ResourceType   # 目标资源类型
    resource_id: str              # 目标资源 ID
    action: str                   # 请求执行的操作
    arguments: dict[str, Any]     # 操作参数
    risk_level: RiskLevel         # 操作的风险等级

    status: str = "pending"             # 审批状态，默认为待审批
    approved_by: str | None = None      # 审批人 ID，未审批时可为空


@dataclass
class AuditEvent:
    """记录一次与权限相关的操作或决策，用于审计。"""

    event_id: str                 # 审计事件 ID
    tenant_id: str                # 所属租户 ID
    user_id: str                  # 操作用户 ID
    resource_type: ResourceType   # 目标资源类型
    resource_id: str              # 目标资源 ID
    action: str                   # 执行或请求的操作
    decision: PermissionDecision  # 权限决策结果
    reason: str                   # 决策原因

    metadata: dict[str, Any] = field(default_factory=dict)  # 扩展审计信息