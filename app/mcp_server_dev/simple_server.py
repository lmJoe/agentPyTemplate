# 从 mcp.server 模块中导入 MCPServer 类
# 用于创建和管理 MCP 服务器
from mcp.server import MCPServer


# 段代码的目的是创建一个简单的 MCP（Model Context Protocol，模型上下文协议）服务器，让 AI 能够通过标准协议调用 Python 函数和读取资源。
# 主要提供两个功能：
# 功能	类型	作用
# add	Tool（工具）	计算两个整数的和
# greeting	Resource（资源）	根据姓名获取问候语
#           用户
#            │
#            ▼
#         AI 大模型
#            │
#            ▼
#        MCP 客户端
#            │
#            │ MCP 协议
#            ▼
#     Simple MCP Server
#            │
#      ┌─────┴─────┐
#      ▼           ▼
#   Tool 工具    Resource 资源
#      │           │
#      ▼           ▼
#    add()      greeting()
#      │           │
#      ▼           ▼
#   计算加法      生成问候语



# 创建一个 MCP 服务器实例
# "Simple MCP Server" 是服务器的名称，可以自定义
mcp = MCPServer("Simple MCP Server")


# 使用 @mcp.tool() 装饰器
# 将下面的 add 函数注册为 MCP 工具（Tool）
# 允许 AI 通过 MCP 客户端调用该函数
@mcp.tool()
def add(a: int, b: int) -> int:
    """
    两个数字相加。

    参数：
        a (int)：第一个整数
        b (int)：第二个整数

    返回：
        int：两个整数相加的结果
    """

    # 计算两个数字的和，并返回结果
    return a + b


# 使用 @mcp.resource() 装饰器
# 将下面的 greeting 函数注册为 MCP 资源（Resource）
# greeting://{name} 是资源的 URI 模板
# {name} 是动态参数，会传递给 greeting 函数
@mcp.resource("greeting://{name}")
def greeting(name: str) -> str:
    """
    根据姓名生成问候语。

    参数：
        name (str)：用户的姓名

    返回：
        str：包含用户姓名的问候语
    """

    # 使用 Python 的 f-string 格式化字符串
    # 将 name 的值插入问候语中并返回
    return f"Hello, {name}!"