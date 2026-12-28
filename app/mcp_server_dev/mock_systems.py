# 从 dataclasses 模块中导入 dataclass 和 field
# dataclass：用于快速定义数据类，自动生成初始化等方法
# field：用于配置数据类字段的默认值、默认工厂等属性
from dataclasses import dataclass, field

# 导入枚举类，用于定义一组固定的常量
from enum import Enum

# 导入 Any 类型，表示变量可以是任意类型
from typing import Any


# 这段代码的整体作用
# 代码一共定义了 1 个枚举类和 4 个数据类。
# | 类名 | 中文含义 | 主要作用 |
# |---|---|---|
# | `MCPToolRiskLevel` | 工具风险等级 | 定义低、中、高三种风险等级 |
# | `EnterpriseToolMeta` | 工具元数据 | 描述工具功能、风险等级和权限要求 |
# | `EnterpriseToolCallLog` | 工具调用日志 | 记录工具调用参数、结果、用户等信息 |
# | `EnterpriseResourceMeta` | 资源元数据 | 描述资源地址、格式及访问权限 |
# | `EnterprisePromptMeta` | 提示词元数据 | 描述提示词模板及所需参数 |
#                 企业级 MCP Server
#                         │
#         ┌───────────────┼───────────────┐
#         │               │               │
#       Tools          Resources        Prompts
#       工具管理          资源管理          提示词管理
#         │               │               │
#         ▼               ▼               ▼
#  EnterpriseToolMeta  Enterprise       Enterprise
#         │            ResourceMeta     PromptMeta
#         │
#         ├── 工具名称
#         ├── 工具描述
#         ├── 风险等级 ─── MCPToolRiskLevel
#         ├── 是否只读
#         └── 角色要求
#         │
#         ▼
#      工具执行
#         │
#         ▼
#  EnterpriseToolCallLog
#         │
#         ├── 调用参数
#         ├── 执行结果
#         ├── 错误信息
#         ├── 用户 ID
#         ├── 租户 ID
#         └── 确认状态




# ============================================================
# 1. 定义 MCP 工具风险等级枚举
# ============================================================

# 同时继承 str 和 Enum
# str：使枚举成员具有字符串特性，方便比较和序列化
# Enum：用于定义一组固定的风险等级
class MCPToolRiskLevel(str, Enum):

    # 低风险，例如查询数据、读取文档
    LOW = "low"

    # 中风险，例如修改普通业务数据
    MEDIUM = "medium"

    # 高风险，例如删除数据、执行重要操作
    HIGH = "high"


# ============================================================
# 2. 定义企业级 MCP 工具的元数据
# ============================================================

# @dataclass 装饰器用于自动生成 __init__、__repr__、
# __eq__ 等方法，减少重复代码
@dataclass
class EnterpriseToolMeta:

    # 工具名称，例如 get_user_info
    name: str

    # 工具描述，用于说明工具的功能
    description: str

    # 工具风险等级，默认为低风险
    risk_level: MCPToolRiskLevel = MCPToolRiskLevel.LOW

    # 工具是否为只读操作
    # True：只读取数据
    # False：可能修改、新增或删除数据
    read_only: bool = True

    # 调用该工具所需要的用户角色
    # 例如 ["admin", "manager"]
    # default_factory=list 为每个实例创建独立的空列表
    required_roles: list[str] = field(default_factory=list)


# ============================================================
# 3. 定义企业级 MCP 工具调用日志
# ============================================================

@dataclass
class EnterpriseToolCallLog:

    # 被调用的工具名称
    tool_name: str

    # 调用工具时传入的参数
    # 字典的键为字符串，值可以是任意类型
    # 例如 {"user_id": 1001, "name": "张三"}
    arguments: dict[str, Any]

    # 工具是否执行成功
    # True：执行成功
    # False：执行失败
    success: bool

    # 工具执行后的返回结果
    # 可以是字符串、数字、列表、字典等任意类型
    # 默认值为 None
    result: Any = None

    # 工具执行失败时的错误信息
    # str | None 表示可以是字符串，也可以是 None
    error_message: str | None = None

    # 调用工具的用户 ID
    # 默认使用 anonymous，表示匿名用户
    user_id: str = "anonymous"

    # 租户 ID，用于区分不同企业或组织
    # 默认租户为 tenant_001
    tenant_id: str = "tenant_001"

    # 是否已经进行操作确认
    # 可用于记录高风险操作的二次确认状态
    # True：已确认
    # False：未确认
    confirmed: bool = False


# ============================================================
# 4. 定义企业级 MCP 资源的元数据
# ============================================================

@dataclass
class EnterpriseResourceMeta:

    # 资源的唯一标识地址
    # 例如 docs://company/policy
    uri: str

    # 资源标题，通常用于界面展示
    title: str

    # 资源描述，用于说明资源的具体内容和用途
    description: str

    # 资源的 MIME 类型，用于描述数据格式
    # 默认使用 Markdown 文本格式
    mime_type: str = "text/markdown"

    # 访问该资源所需要的用户角色
    # 每个资源实例拥有独立的角色列表
    required_roles: list[str] = field(default_factory=list)


# ============================================================
# 5. 定义企业级 MCP 提示词的元数据
# ============================================================

@dataclass
class EnterprisePromptMeta:

    # 提示词模板名称，例如 generate_report
    name: str

    # 提示词标题，通常用于界面展示
    title: str

    # 提示词描述，用于说明提示词的用途
    description: str

    # 提示词模板所需要的参数名称列表
    # 例如 ["company_name", "year", "month"]
    # 默认创建一个独立的空列表
    arguments: list[str] = field(default_factory=list)