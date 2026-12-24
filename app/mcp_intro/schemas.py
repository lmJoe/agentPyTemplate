# dataclass：自动为类生成 __init__、__repr__、__eq__ 等方法
# field：用于配置数据类字段，例如指定默认值工厂
from dataclasses import dataclass, field

# Enum：用于定义枚举类型
from enum import Enum

# Any：表示任意数据类型
# Callable：表示可调用对象，例如函数或方法
from typing import Any, Callable


# MCPTool：
# 标准化工具

# MCPResource：
# 标准化资源

# MCPPrompt：
# 标准化提示词模板


# ============================================================
# 1. MCP 基础能力类型（枚举）
# ============================================================

class MCPPrimitiveType(str, Enum):
    """
    定义 MCP 支持的三种基础能力类型。

    同时继承 str 和 Enum，使枚举成员具有字符串特性，
    方便进行字符串比较和 JSON 序列化。
    """

    TOOL = "tool"          # 工具：用于执行具体操作
    RESOURCE = "resource"  # 资源：用于提供数据或上下文信息
    PROMPT = "prompt"      # 提示词：用于提供可复用的提示词模板


# ============================================================
# 2. MCP 工具定义
# ============================================================

@dataclass
class MCPTool:
    """
    描述一个 MCP 工具。

    工具通常对应一个可以被调用的 Python 函数，
    例如查询天气、执行计算、读取文件等。
    """

    # 工具名称，通常作为工具的唯一标识
    name: str

    # 工具描述，帮助大模型理解工具的用途
    description: str

    # 工具的输入参数规范，通常采用 JSON Schema 格式
    # 用于描述参数名称、参数类型、必填项等信息
    input_schema: dict[str, Any]

    # 工具实际执行的函数
    # ... 表示可以接受不同形式的参数
    # Any 表示可以返回任意类型的结果
    func: Callable[..., Any]

    # 是否为只读工具，默认为 True
    # 例如查询天气、查询数据库等
    read_only: bool = True

    # 是否为危险操作，默认为 False
    # 例如删除文件、修改数据库等
    # 可供上层程序判断是否需要用户确认
    dangerous: bool = False


# ============================================================
# 3. MCP 资源定义
# ============================================================

@dataclass
class MCPResource:
    """
    描述一个 MCP 资源。

    资源主要用于向大模型提供数据和上下文，
    例如文档内容、配置文件、数据库记录等。
    """

    # 资源的统一资源标识符，用于定位资源
    # 例如 file:///docs/readme.txt
    uri: str

    # 资源名称
    name: str

    # 资源描述，说明资源的内容和用途
    description: str

    # 资源的 MIME 类型，表示数据格式
    # 例如 text/plain、application/json、text/markdown
    mime_type: str

    # 资源的实际内容
    # 当前设计使用字符串存储资源内容
    content: str


# ============================================================
# 4. MCP 提示词模板定义
# ============================================================

@dataclass
class MCPPrompt:
    """
    描述一个可以重复使用的 MCP 提示词模板。

    通过传入不同的参数，可以动态生成不同的提示词。
    """

    # 提示词名称
    name: str

    # 提示词描述，说明该模板的用途
    description: str

    # 提示词需要的参数名称列表
    # 例如 ["topic", "language"]
    arguments: list[str]

    # 提示词模板，可以包含待替换的占位符
    # 例如 "请使用{language}介绍{topic}"
    template: str


# ============================================================
# 5. MCP 工具调用请求
# ============================================================

@dataclass
class MCPToolCall:
    """
    描述一次工具调用请求。

    记录准备调用哪个工具，以及调用时需要传入哪些参数。
    """

    # 需要调用的工具名称
    name: str

    # 调用工具时传入的实际参数
    # 例如 {"a": 10, "b": 20}
    arguments: dict[str, Any]


# ============================================================
# 6. MCP 工具执行结果
# ============================================================

@dataclass
class MCPToolResult:
    """
    描述一次工具调用的执行结果。

    可以统一封装成功结果和失败信息，
    方便上层程序进行后续处理。
    """

    # 被调用的工具名称
    name: str

    # 工具是否执行成功
    # True 表示成功，False 表示失败
    success: bool

    # 工具执行成功后返回的数据
    # 可以是字符串、数字、字典、列表等任意类型
    # 默认值为 None
    result: Any = None

    # 工具执行失败时的错误信息
    # 类型可以是字符串或者 None
    # 默认值为 None
    error_message: str | None = None


# ============================================================
# 7. MCP 服务器基本信息
# ============================================================

@dataclass
class MCPServerInfo:
    """
    描述一个 MCP 服务器的基本信息及其支持的能力。
    """

    # 服务器名称
    name: str

    # 服务器版本号，例如 "1.0.0"
    version: str

    # 服务器功能描述
    description: str

    # 服务器支持的能力类型列表
    # 例如工具、资源、提示词
    #
    # default_factory=list 表示每次创建实例时，
    # 都会生成一个新的空列表，避免不同实例共享同一个列表
    capabilities: list[MCPPrimitiveType] = field(default_factory=list)


# ============================================================
# 8. MCP 服务器能力清单
# ============================================================

@dataclass
class MCPServerManifest:
    """
    描述 MCP 服务器对外提供的完整能力清单。

    可以让客户端了解服务器提供了哪些工具、
    资源以及提示词模板。
    """

    # 服务器的基本信息
    server: MCPServerInfo

    # 工具信息列表
    # 每个字典可以包含工具名称、描述、输入参数规范等
    tools: list[dict[str, Any]]

    # 资源信息列表
    # 每个字典可以包含资源 URI、名称、描述等
    resources: list[dict[str, Any]]

    # 提示词信息列表
    # 每个字典可以包含提示词名称、描述、参数等
    prompts: list[dict[str, Any]]


# ============================================================
# 9. MCP Host 运行结果
# ============================================================

@dataclass
class MCPHostRunResult:
    """
    描述 MCP Host（宿主应用）处理一次用户请求后的结果。

    可以记录从用户提出问题、选择工具、执行工具，
    到生成最终回答的整个处理过程。
    """

    # 用户最初提出的请求
    user_request: str

    # 本次请求选择使用的工具名称
    # 如果不需要调用工具，则可以为 None
    selected_tool: str | None

    # 工具执行结果
    # 如果没有调用工具，则可以为 None
    tool_result: MCPToolResult | None

    # 最终返回给用户的回答
    final_answer: str

    # 执行过程记录，方便调试和追踪
    # 例如接收请求、选择工具、调用工具、生成回答等
    # 每个实例拥有独立的空列表
    trace: list[str] = field(default_factory=list)