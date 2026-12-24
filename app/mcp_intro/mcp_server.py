# 将 dataclass 数据类对象转换成字典
from dataclasses import asdict

# 导入已有的传统业务系统接口
from app.mcp_intro.legacy_tools import (
    LegacyCrmApi,             # CRM 客户管理系统
    LegacyKnowledgeBaseApi,   # 知识库系统
    LegacyOrderApi,           # 订单管理系统
)

# 导入 MCP 相关的数据模型
from app.mcp_intro.schemas import (
    MCPPrimitiveType,    # MCP 能力类型枚举
    MCPPrompt,           # 提示词模板
    MCPResource,         # 资源对象
    MCPServerInfo,       # 服务器基本信息
    MCPServerManifest,   # 服务器能力清单
    MCPTool,             # 工具定义
    MCPToolCall,         # 工具调用请求
    MCPToolResult,       # 工具执行结果
)


class TeachingMCPServer:
    """
    教学版 MCP Server。

    目标：
    1. 统一暴露 tools。
    2. 统一暴露 resources。
    3. 统一暴露 prompts。
    4. 让不同 Host 可以通过同一种方式调用。
    """

    # 初始化 MCP 服务器
    def __init__(self):

        # 创建传统业务系统的实例
        self.order_api = LegacyOrderApi()
        self.kb_api = LegacyKnowledgeBaseApi()
        self.crm_api = LegacyCrmApi()

        # 定义 MCP 服务器的基本信息
        self.server_info = MCPServerInfo(
            name="enterprise-demo-mcp-server",  # 服务器名称
            version="0.1.0",                    # 服务器版本
            description="企业系统 MCP Server 教学版",

            # 声明服务器支持的三种能力
            capabilities=[
                MCPPrimitiveType.TOOL,      # 工具
                MCPPrimitiveType.RESOURCE,  # 资源
                MCPPrimitiveType.PROMPT,    # 提示词
            ],
        )

        # 初始化并注册所有工具、资源和提示词
        self.tools = self._build_tools()
        self.resources = self._build_resources()
        self.prompts = self._build_prompts()

    # ========================================================
    # 1. 获取工具列表
    # ========================================================

    def list_tools(self) -> list[dict]:
        # 遍历所有已注册工具，返回工具的基本信息
        # 不对外暴露实际执行的 Python 函数
        return [
            {
                "name": tool.name,                  # 工具名称
                "description": tool.description,    # 工具描述
                "input_schema": tool.input_schema,  # 输入参数规范
                "read_only": tool.read_only,        # 是否只读
                "dangerous": tool.dangerous,        # 是否为高风险操作
            }
            for tool in self.tools.values()
        ]

    # ========================================================
    # 2. 统一调用工具
    # ========================================================

    def call_tool(
        self,
        tool_call: MCPToolCall,     # 工具调用请求
        confirmed: bool = False,    # 是否已经人工确认
    ) -> MCPToolResult:

        # 根据工具名称，从工具字典中查找对应的工具
        tool = self.tools.get(tool_call.name)

        # 如果工具不存在，返回失败结果
        if not tool:
            return MCPToolResult(
                name=tool_call.name,
                success=False,
                error_message=f"工具不存在：{tool_call.name}",
            )

        # 如果是高风险工具，并且调用方未传入确认标记，则拒绝执行
        if tool.dangerous and not confirmed:
            return MCPToolResult(
                name=tool_call.name,
                success=False,
                error_message=f"高风险工具需要人工确认：{tool_call.name}",
            )

        try:
            # 使用 ** 将参数字典解包，传递给工具对应的函数
            # 例如 {"order_id": "001"}
            # 相当于执行 tool.func(order_id="001")
            result = tool.func(**tool_call.arguments)

            # 执行成功，统一封装工具返回结果
            return MCPToolResult(
                name=tool_call.name,
                success=True,
                result=result,
            )

        except Exception as exc:
            # 捕获工具执行过程中产生的异常
            # 将异常信息封装成统一的失败结果
            return MCPToolResult(
                name=tool_call.name,
                success=False,
                error_message=str(exc),
            )

    # ========================================================
    # 3. 获取资源列表
    # ========================================================

    def list_resources(self) -> list[dict]:
        # 返回所有资源的基本信息，不包含资源的实际正文
        return [
            {
                "uri": resource.uri,                  # 资源唯一标识
                "name": resource.name,                # 资源名称
                "description": resource.description,  # 资源描述
                "mime_type": resource.mime_type,      # 资源内容格式
            }
            for resource in self.resources.values()
        ]

    # ========================================================
    # 4. 读取指定资源
    # ========================================================

    def read_resource(
        self,
        uri: str,  # 资源唯一标识，例如 kb://refund-policy
    ) -> MCPResource:

        # 根据 URI 查找对应的资源
        resource = self.resources.get(uri)

        # 如果资源不存在，抛出异常
        if not resource:
            raise FileNotFoundError(
                f"资源不存在：{uri}"
            )

        # 返回完整的资源对象，包含实际正文内容
        return resource

    # ========================================================
    # 5. 获取提示词模板列表
    # ========================================================

    def list_prompts(self) -> list[dict]:
        # 返回所有提示词模板的基本信息
        return [
            {
                "name": prompt.name,                # 提示词名称
                "description": prompt.description,  # 提示词描述
                "arguments": prompt.arguments,      # 所需参数列表
            }
            for prompt in self.prompts.values()
        ]

    # ========================================================
    # 6. 获取并填充提示词模板
    # ========================================================

    def get_prompt(
        self,
        name: str,        # 提示词模板名称
        arguments: dict,  # 需要填充的参数
    ) -> str:

        # 根据名称查找提示词模板
        prompt = self.prompts.get(name)

        # 如果模板不存在，抛出异常
        if not prompt:
            raise ValueError(
                f"Prompt 不存在：{name}"
            )

        # 获取原始提示词模板内容
        content = prompt.template

        # 遍历传入的参数，将模板中的占位符替换为实际值
        # 例如将 {{question}} 替换为 "我的订单可以退款吗？"
        for key, value in arguments.items():
            content = content.replace(
                "{{" + key + "}}",
                str(value),
            )

        # 返回填充参数后的完整提示词
        return content

    # ========================================================
    # 7. 获取服务器完整能力清单
    # ========================================================

    def get_manifest(self) -> MCPServerManifest:
        # 将服务器信息、工具、资源和提示词统一封装
        # 方便 MCP Host 一次性了解服务器提供的所有能力
        return MCPServerManifest(
            server=self.server_info,          # 服务器基本信息
            tools=self.list_tools(),          # 工具列表
            resources=self.list_resources(),  # 资源列表
            prompts=self.list_prompts(),      # 提示词列表
        )

    # ========================================================
    # 8. 构建并注册 MCP 工具
    # ========================================================

    def _build_tools(self) -> dict[str, MCPTool]:
        # 使用字典管理所有工具
        # key 为工具名称，value 为 MCPTool 对象
        return {

            # -------------------- 订单查询工具 --------------------
            "query_order": MCPTool(
                name="query_order",
                description="根据订单号查询订单状态和物流信息。",

                # 使用 JSON Schema 描述工具的输入参数
                input_schema={
                    "type": "object",
                    "properties": {
                        "order_id": {
                            "type": "string",
                            "description": "订单号",
                        }
                    },
                    "required": ["order_id"],  # 必填参数
                },

                # 绑定实际执行的方法，调用工具时才会执行
                func=self._query_order,

                read_only=True,   # 只读操作
                dangerous=False,  # 非高风险操作
            ),

            # -------------------- 知识库检索工具 --------------------
            "search_knowledge_base": MCPTool(
                name="search_knowledge_base",
                description="检索企业知识库，适合查询退款、物流、售后、内部规则。",

                # 定义知识库查询参数
                input_schema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "检索关键词或问题",
                        }
                    },
                    "required": ["query"],
                },

                # 绑定知识库查询方法
                func=self._search_kb,

                read_only=True,
                dangerous=False,
            ),

            # -------------------- 客户信息查询工具 --------------------
            "query_customer": MCPTool(
                name="query_customer",
                description="根据手机号查询客户等级和标签。",

                # 定义客户查询参数
                input_schema={
                    "type": "object",
                    "properties": {
                        "mobile": {
                            "type": "string",
                            "description": "客户手机号",
                        }
                    },
                    "required": ["mobile"],
                },

                # 绑定 CRM 客户查询方法
                func=self._query_customer,

                read_only=True,
                dangerous=False,
            ),

            # -------------------- 订单退款工具 --------------------
            "refund_order": MCPTool(
                name="refund_order",
                description="为订单发起退款。高风险写操作，必须人工确认。",

                # 定义退款所需的订单号和退款原因
                input_schema={
                    "type": "object",
                    "properties": {
                        "order_id": {
                            "type": "string",
                            "description": "订单号",
                        },
                        "reason": {
                            "type": "string",
                            "description": "退款原因",
                        },
                    },

                    # 订单号和退款原因都必须提供
                    "required": ["order_id", "reason"],
                },

                # 绑定退款处理方法
                func=self._refund_order,

                read_only=False,  # 写操作
                dangerous=True,   # 高风险操作，需要确认后才能执行
            ),
        }

    # ========================================================
    # 9. 构建并注册 MCP 资源
    # ========================================================

    def _build_resources(self) -> dict[str, MCPResource]:
        # 使用 URI 作为字典的键，方便后续查找资源
        return {
            # kb://refund-policy 是一个 URI（统一资源标识符），用于唯一标识一份资源，可以理解为这份文档的地址。
            # kb://refund-policy 拆开来看
            # kb	Knowledge Base 的缩写，表示知识库，是开发者自定义的标识方案
            # ://	这里用于分隔方案名称和后面的地址部分
            # refund-policy	表示退款规则
            # 这里的 kb:// 是开发者自己定义的，并不需要真正存在一个可以通过浏览器访问的网站。

            # # 第一个：作为字典的 key，方便查找资源
            # "kb://refund-policy": MCPResource(
            # 第二个：作为资源对象自身的属性，记录资源的唯一标识
            # uri="kb://refund-policy",



            # 注册退款规则文档
            "kb://refund-policy": MCPResource(
                uri="kb://refund-policy",
                name="退款规则文档",
                description="企业内部退款规则。",
                mime_type="text/markdown",  # Markdown 文档格式

                # 资源的实际内容
                content=(
                    "# 退款规则\n\n"
                    "订单未发货可以申请退款；"
                    "订单已发货需要用户收到货后走售后流程。"
                ),
            ),

            # 注册物流规则文档
            "kb://logistics-policy": MCPResource(
                uri="kb://logistics-policy",
                name="物流规则文档",
                description="企业内部物流异常处理规则。",
                mime_type="text/markdown",

                # 资源的实际内容
                content=(
                    "# 物流规则\n\n"
                    "物流超过 7 天未更新，可以联系人工客服进行排查。"
                ),
            ),
        }

    # ========================================================
    # 10. 构建并注册 MCP 提示词模板
    # ========================================================

    def _build_prompts(self) -> dict[str, MCPPrompt]:
        # 使用提示词名称作为字典的键
        return {

            # 客服回复提示词模板
            "customer_service_reply": MCPPrompt(
                name="customer_service_reply",
                description="电商客服回复模板。",

                # 模板需要用户问题和参考资料两个参数
                arguments=["question", "context"],

                # 使用双花括号定义待替换的占位符
                template=(
                    "你是电商客服助手。\n"
                    "用户问题：{{question}}\n"
                    "参考资料：{{context}}\n"
                    "请用口语化方式回答，不能编造。"
                ),
            ),

            # 退款审核提示词模板
            "refund_review": MCPPrompt(
                name="refund_review",
                description="退款审核 Prompt 模板。",

                # 模板需要订单信息和退款规则两个参数
                arguments=["order_info", "policy"],

                # 提供给大模型进行退款判断的提示词
                template=(
                    "请根据订单信息和退款规则判断是否可以退款。\n"
                    "订单信息：{{order_info}}\n"
                    "退款规则：{{policy}}\n"
                    "输出：是否可退、原因、是否需要人工确认。"
                ),
            ),
        }

    # ========================================================
    # 11. 工具对应的实际业务执行方法
    # ========================================================

    # 查询订单
    def _query_order(
        self,
        order_id: str,
    ) -> dict:
        # 调用传统订单系统的查询接口
        return self.order_api.get_order(order_id)

    # 检索知识库
    def _search_kb(
        self,
        query: str,
    ) -> list[dict]:
        # 将工具传入的 query 参数传给传统知识库接口
        return self.kb_api.search_docs(query)

    # 查询客户信息
    def _query_customer(
        self,
        mobile: str,
    ) -> dict:
        # 调用传统 CRM 系统的客户查询接口
        return self.crm_api.get_customer(mobile)

    # 发起订单退款
    def _refund_order(
        self,
        order_id: str,
        reason: str,
    ) -> dict:
        # 模拟发起退款申请，不会真正执行退款操作
        return {
            "order_id": order_id,          # 订单编号
            "status": "refund_requested",  # 已申请退款
            "reason": reason,              # 退款原因
            "message": "已模拟发起退款申请。",
        }

    # ========================================================
    # 12. 将服务器能力清单转换成字典
    # ========================================================

    def manifest_as_dict(self) -> dict:
        # 获取完整的服务器能力清单
        # 使用 asdict() 将数据类及其嵌套对象转换成字典
        # 方便后续进行 JSON 序列化和数据传输
        return asdict(self.get_manifest())