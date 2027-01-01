# 导入 dataclasses 模块中的 asdict 函数
# 用于将 dataclass 数据类实例转换为 Python 字典
# 方便 FastAPI 返回数据以及后续 JSON 序列化
from dataclasses import asdict


# ============================================================
# 1. 导入模拟企业业务系统
# ============================================================

from app.mcp_server_dev.mock_systems import (
    MockCRMSystem,            # 模拟 CRM 客户管理系统
    MockKnowledgeBaseSystem,  # 模拟企业知识库系统
    MockOrderSystem,          # 模拟订单管理系统
)


# ============================================================
# 2. 导入自定义数据结构
# ============================================================

from app.mcp_server_dev.schemas import (
    EnterprisePromptMeta,    # MCP 提示词元数据
    EnterpriseResourceMeta,  # MCP 资源元数据
    EnterpriseToolCallLog,   # MCP 工具调用日志
    EnterpriseToolMeta,      # MCP 工具元数据
    MCPToolRiskLevel,        # MCP 工具风险等级枚举
)


# ============================================================
# 3. 定义企业级本地 MCP 注册中心
# ============================================================

class EnterpriseMCPLocalRegistry:
    """
    教学版本地 MCP Registry。

    说明：
    真实 MCP Server 通过 MCP 协议暴露能力。
    这个 Registry 是为了让 FastAPI 和脚本可以本地测试同样的业务能力。
    """

    # ========================================================
    # 4. 初始化注册中心
    # ========================================================

    def __init__(self):
        # 创建模拟订单系统实例
        # 负责订单查询、订单退款等业务
        self.order_system = MockOrderSystem()

        # 创建模拟 CRM 客户管理系统实例
        # 负责查询客户等级、标签、历史订单等信息
        self.crm_system = MockCRMSystem()

        # 创建模拟企业知识库系统实例
        # 负责检索企业规则、读取规则文档等
        self.kb_system = MockKnowledgeBaseSystem()

        # 初始化工具调用日志列表
        # 列表中的每个元素都是 EnterpriseToolCallLog 类型
        # 用于记录工具调用成功、失败、权限不足等情况
        # 当前日志保存在内存中，程序重启后会丢失
        self.logs: list[EnterpriseToolCallLog] = []

        # ====================================================
        # 5. 注册 MCP Tools（工具）
        # ====================================================

        # 使用字典保存所有工具的元数据
        #
        # key：工具名称
        # value：EnterpriseToolMeta 工具元数据对象
        #
        # 这里只负责描述工具的基本信息和权限规则
        # 真正的业务执行逻辑在 _execute_tool() 方法中
        self.tools = {

            # ------------------------------------------------
            # 工具1：查询订单状态
            # ------------------------------------------------

            "query_order_status": EnterpriseToolMeta(

                # 工具名称，用于程序调用
                name="query_order_status",

                # 工具功能描述
                description="根据订单号查询订单状态、金额、物流和是否可退款。",

                # 工具风险等级：低风险
                risk_level=MCPToolRiskLevel.LOW,

                # 是否为只读操作
                # True 表示该工具被标记为只查询数据
                read_only=True,

                # 允许调用该工具的角色
                # customer_service：客服
                # admin：管理员
                required_roles=["customer_service", "admin"],
            ),

            # ------------------------------------------------
            # 工具2：搜索企业规则
            # ------------------------------------------------

            "search_enterprise_policy": EnterpriseToolMeta(

                # 工具名称
                name="search_enterprise_policy",

                # 工具功能描述
                description="检索企业内部退款、物流、售后规则。",

                # 低风险操作
                risk_level=MCPToolRiskLevel.LOW,

                # 只读操作
                read_only=True,

                # 客服和管理员均可调用
                required_roles=["customer_service", "admin"],
            ),

            # ------------------------------------------------
            # 工具3：查询客户信息
            # ------------------------------------------------

            "query_customer_profile": EnterpriseToolMeta(

                # 工具名称
                name="query_customer_profile",

                # 工具功能描述
                description="根据手机号查询客户等级、标签和近期订单。",

                # 客户信息涉及个人隐私
                # 因此设置为中风险操作
                risk_level=MCPToolRiskLevel.MEDIUM,

                # 只读操作
                read_only=True,

                # 客服和管理员均可调用
                required_roles=["customer_service", "admin"],
            ),

            # ------------------------------------------------
            # 工具4：发起订单退款
            # ------------------------------------------------

            "refund_order": EnterpriseToolMeta(

                # 工具名称
                name="refund_order",

                # 工具功能描述
                description="为订单发起退款申请。",

                # 退款可能涉及资金和订单状态变更
                # 因此设置为高风险操作
                risk_level=MCPToolRiskLevel.HIGH,

                # False 表示该工具属于写操作
                # 可能修改业务系统中的数据
                read_only=False,

                # 只有管理员角色可以调用退款工具
                required_roles=["admin"],
            ),
        }

        # ====================================================
        # 6. 注册 MCP Resources（资源）
        # ====================================================

        # 使用字典保存资源的元数据信息
        #
        # key：资源的唯一标识 URI
        # value：EnterpriseResourceMeta 资源元数据对象
        #
        # 此处只保存资源描述
        # 实际文档内容在 read_resource() 中读取
        self.resources = {

            # ------------------------------------------------
            # 资源1：退款规则
            # ------------------------------------------------

            "policy://refund": EnterpriseResourceMeta(

                # 资源唯一标识
                uri="policy://refund",

                # 资源展示名称
                title="退款规则",

                # 资源描述
                description="企业内部退款规则文档。",

                # 允许读取该资源的角色
                required_roles=["customer_service", "admin"],
            ),

            # ------------------------------------------------
            # 资源2：物流规则
            # ------------------------------------------------

            "policy://logistics": EnterpriseResourceMeta(

                # 资源唯一标识
                uri="policy://logistics",

                # 资源展示名称
                title="物流规则",

                # 资源描述
                description="企业内部物流规则文档。",

                # 允许读取该资源的角色
                required_roles=["customer_service", "admin"],
            ),
        }

        # ====================================================
        # 7. 注册 MCP Prompts（提示词模板）
        # ====================================================

        # 使用字典保存提示词模板的元数据
        #
        # key：提示词模板名称
        # value：EnterprisePromptMeta 提示词元数据对象
        #
        # 模板的具体内容在 render_prompt() 方法中定义
        self.prompts = {

            # ------------------------------------------------
            # 提示词1：客服回复模板
            # ------------------------------------------------

            "customer_service_reply": EnterprisePromptMeta(

                # 提示词名称
                name="customer_service_reply",

                # 提示词展示标题
                title="客服回复模板",

                # 提示词功能描述
                description="根据问题和参考资料生成客服回复。",

                # 使用该提示词需要传入的参数名称
                # question：用户问题
                # context：参考资料
                arguments=["question", "context"],
            ),

            # ------------------------------------------------
            # 提示词2：退款审核模板
            # ------------------------------------------------

            "refund_review_prompt": EnterprisePromptMeta(

                # 提示词名称
                name="refund_review_prompt",

                # 提示词展示标题
                title="退款审核模板",

                # 提示词功能描述
                description="根据订单信息和退款规则做退款审核。",

                # order_info：订单信息
                # policy：退款规则
                arguments=["order_info", "policy"],
            ),
        }

    # ========================================================
    # 8. 获取当前角色可以使用的工具列表
    # ========================================================

    def list_tools(
        self,
        role: str,  # 当前用户的角色，例如 admin、customer_service
    ) -> list[dict]:

        # 使用列表推导式生成工具列表
        return [

            # 将工具元数据对象转换成普通字典
            asdict(meta)

            # 遍历所有已经注册的工具元数据
            for meta in self.tools.values()

            # 判断当前角色是否在工具允许的角色列表中
            # 只有拥有权限的工具才会被返回
            if role in meta.required_roles
        ]

    # ========================================================
    # 9. 调用 MCP 工具（核心方法）
    # ========================================================

    def call_tool(
        self,

        # 需要调用的工具名称
        tool_name: str,

        # 调用工具时传入的参数字典
        # 例如 {"order_id": "10001"}
        arguments: dict,

        # 当前调用者的角色
        role: str,

        # 当前调用者的用户 ID
        # 默认值 anonymous 表示匿名用户
        user_id: str = "anonymous",

        # 当前调用者所属的租户 ID
        # 用于记录工具调用来自哪个企业或组织
        tenant_id: str = "tenant_001",

        # 是否已经完成确认
        # 默认 False，表示尚未确认
        confirmed: bool = False,

    ) -> dict:

        # ----------------------------------------------------
        # 第一步：根据工具名称获取工具元数据
        # ----------------------------------------------------

        # 使用字典的 get() 方法查找工具
        # 如果工具不存在，则返回 None
        meta = self.tools.get(tool_name)

        # ----------------------------------------------------
        # 第二步：检查工具是否存在
        # ----------------------------------------------------

        if not meta:

            # 工具不存在时，记录失败日志并直接返回
            # 后续业务逻辑不会继续执行
            return self._log_and_return(

                # 调用的工具名称
                tool_name=tool_name,

                # 调用时传入的参数
                arguments=arguments,

                # 标记调用失败
                success=False,

                # 记录失败原因
                error_message=f"工具不存在：{tool_name}",

                # 记录调用者信息
                user_id=user_id,

                # 记录租户信息
                tenant_id=tenant_id,

                # 记录是否确认
                confirmed=confirmed,
            )

        # ----------------------------------------------------
        # 第三步：检查用户是否拥有工具调用权限
        # ----------------------------------------------------

        # 如果当前用户角色不在工具允许的角色列表中
        # 则拒绝调用该工具
        if role not in meta.required_roles:

            # 即使用户知道工具名称
            # 也不能绕过这里的角色权限检查
            return self._log_and_return(
                tool_name=tool_name,
                arguments=arguments,
                success=False,
                error_message=f"角色 {role} 无权调用工具 {tool_name}",
                user_id=user_id,
                tenant_id=tenant_id,
                confirmed=confirmed,
            )

        # ----------------------------------------------------
        # 第四步：检查高风险工具是否已经确认
        # ----------------------------------------------------

        # 同时满足以下两个条件时拒绝执行：
        # 1. 当前工具属于高风险工具
        # 2. 当前操作尚未确认
        #
        # 例如管理员申请退款时，需要 confirmed=True
        # 注意：这里只检查传入的标志，不会自动发起人工审批
        if meta.risk_level == MCPToolRiskLevel.HIGH and not confirmed:

            return self._log_and_return(
                tool_name=tool_name,
                arguments=arguments,
                success=False,
                error_message=f"高风险工具 {tool_name} 需要人工确认。",
                user_id=user_id,
                tenant_id=tenant_id,
                confirmed=confirmed,
            )

        # ----------------------------------------------------
        # 第五步：执行具体业务工具
        # ----------------------------------------------------

        try:

            # 调用内部工具执行方法
            # 根据工具名称执行不同的业务逻辑
            # 并获取业务系统返回的结果
            result = self._execute_tool(tool_name, arguments)

            # 工具正常返回后记录成功日志
            # 并将调用日志转换为字典返回
            #
            # 注意：success=True 表示方法正常返回
            # 具体业务是否成功还要查看 result 的内容
            return self._log_and_return(
                tool_name=tool_name,
                arguments=arguments,
                success=True,
                result=result,
                user_id=user_id,
                tenant_id=tenant_id,
                confirmed=confirmed,
            )

        # ----------------------------------------------------
        # 第六步：捕获工具执行过程中的异常
        # ----------------------------------------------------

        except Exception as exc:

            # 如果执行过程中出现异常，例如：
            # 1. 缺少必要参数
            # 2. 业务系统抛出异常
            # 3. 数据库连接失败
            # 4. 外部 API 调用失败
            #
            # 则记录失败日志，并返回异常信息
            return self._log_and_return(
                tool_name=tool_name,
                arguments=arguments,
                success=False,

                # 将异常对象转换成字符串
                error_message=str(exc),

                user_id=user_id,
                tenant_id=tenant_id,
                confirmed=confirmed,
            )

    # ========================================================
    # 10. 获取当前角色可以访问的资源列表
    # ========================================================

    def list_resources(
        self,

        # 当前用户角色
        role: str,

    ) -> list[dict]:

        # 遍历所有已经注册的资源
        # 只返回当前角色有权限读取的资源元数据
        return [

            # 将资源元数据转换成字典
            asdict(meta)

            # 遍历所有资源
            for meta in self.resources.values()

            # 根据角色过滤资源
            if role in meta.required_roles
        ]

    # ========================================================
    # 11. 读取指定的 MCP 资源
    # ========================================================

    def read_resource(
        self,

        # 需要读取的资源 URI
        # 例如 policy://refund
        uri: str,

        # 当前用户角色
        role: str,

    ) -> dict:

        # 根据 URI 查找对应的资源元数据
        meta = self.resources.get(uri)

        # ----------------------------------------------------
        # 第一步：判断资源是否存在
        # ----------------------------------------------------

        if not meta:

            # 如果资源不存在，则抛出资源不存在异常
            raise FileNotFoundError(
                f"资源不存在：{uri}"
            )

        # ----------------------------------------------------
        # 第二步：判断当前角色是否有读取权限
        # ----------------------------------------------------

        if role not in meta.required_roles:

            # 如果没有权限，则抛出权限异常
            raise PermissionError(
                f"角色 {role} 无权读取资源 {uri}"
            )

        # ----------------------------------------------------
        # 第三步：根据资源 URI 获取实际文档内容
        # ----------------------------------------------------

        # 如果读取的是退款规则
        if uri == "policy://refund":

            # 调用知识库系统读取退款规则文档
            content = self.kb_system.read_policy("refund")

        # 如果读取的是物流规则
        elif uri == "policy://logistics":

            # 调用知识库系统读取物流规则文档
            content = self.kb_system.read_policy("logistics")

        else:

            # 如果已经注册资源，但没有实现对应的读取逻辑
            # 当前代码会返回空字符串
            content = ""

        # ----------------------------------------------------
        # 第四步：将资源元数据与文档内容合并返回
        # ----------------------------------------------------

        return {

            # ** 表示字典解包
            # 将资源元数据字典中的所有键值对展开
            **asdict(meta),

            # 添加资源的实际内容
            "content": content,
        }

    # ========================================================
    # 12. 获取所有提示词模板列表
    # ========================================================

    def list_prompts(self) -> list[dict]:

        # 遍历所有提示词模板
        # 将提示词元数据转换成字典并返回
        #
        # 当前方法没有进行角色权限过滤
        return [
            asdict(meta)
            for meta in self.prompts.values()
        ]

    # ========================================================
    # 13. 渲染提示词模板
    # ========================================================

    def render_prompt(
        self,

        # 提示词模板名称
        name: str,

        # 渲染提示词需要传入的参数
        arguments: dict,

    ) -> str:

        # ----------------------------------------------------
        # 模板1：客服回复模板
        # ----------------------------------------------------

        if name == "customer_service_reply":

            # 使用 f-string 将参数动态插入提示词
            #
            # arguments.get("question", "")
            # 获取用户问题，如果该键不存在则返回空字符串
            #
            # arguments.get("context", "")
            # 获取参考资料，如果该键不存在则返回空字符串
            #
            # strip() 用于删除字符串首尾的空白字符和换行符
            return f"""
你是电商客服助手。

用户问题：
{arguments.get("question", "")}

参考资料：
{arguments.get("context", "")}

请用自然、口语化方式回答。
资料不足时说明“我这边暂时无法确认”。
""".strip()

        # ----------------------------------------------------
        # 模板2：退款审核模板
        # ----------------------------------------------------

        if name == "refund_review_prompt":

            # 将订单信息和退款规则组合成完整的提示词
            # 用于后续交给大模型分析退款条件
            #
            # 当前方法只负责生成提示词文本
            # 不会自动调用大模型，也不会执行退款
            return f"""
请根据订单信息和退款规则判断是否可以退款。

订单信息：
{arguments.get("order_info", "")}

退款规则：
{arguments.get("policy", "")}

输出：
1. 是否可退
2. 判断依据
3. 是否需要人工确认
4. 客服回复建议
""".strip()

        # 如果传入的提示词名称没有匹配任何模板
        # 则抛出参数值异常
        raise ValueError(
            f"Prompt 不存在：{name}"
        )

    # ========================================================
    # 14. 获取工具调用日志
    # ========================================================

    def list_logs(self) -> list[dict]:

        # 遍历内存中的所有工具调用日志
        # 将每个日志对象转换成字典后返回
        #
        # 当前方法没有进行角色权限检查和租户过滤
        return [
            asdict(log)
            for log in self.logs
        ]

    # ========================================================
    # 15. 内部方法：执行具体工具的业务逻辑
    # ========================================================

    def _execute_tool(
        self,

        # 需要执行的工具名称
        tool_name: str,

        # 工具执行所需的参数
        arguments: dict,

    ):

        # ----------------------------------------------------
        # 执行工具1：查询订单状态
        # ----------------------------------------------------

        if tool_name == "query_order_status":

            # 从参数字典中获取订单号
            # 调用订单系统查询订单信息
            #
            # 如果 arguments 中没有 order_id
            # 则会抛出 KeyError 异常
            return self.order_system.query_order_status(
                arguments["order_id"]
            )

        # ----------------------------------------------------
        # 执行工具2：搜索企业规则
        # ----------------------------------------------------

        if tool_name == "search_enterprise_policy":

            # 获取用户传入的查询关键词
            # 调用知识库系统执行搜索
            return self.kb_system.search_policy(
                arguments["query"]
            )

        # ----------------------------------------------------
        # 执行工具3：查询客户信息
        # ----------------------------------------------------

        if tool_name == "query_customer_profile":

            # 从参数字典中获取手机号
            # 调用 CRM 系统查询客户信息
            return self.crm_system.query_customer(
                arguments["mobile"]
            )

        # ----------------------------------------------------
        # 执行工具4：发起订单退款
        # ----------------------------------------------------

        if tool_name == "refund_order":

            # 调用订单系统的退款方法
            # 使用关键字参数传入订单号和退款原因
            return self.order_system.refund_order(

                # 退款订单号
                order_id=arguments["order_id"],

                # 退款原因
                reason=arguments["reason"],
            )

        # 如果工具已经注册
        # 但是没有编写对应的执行逻辑
        # 则抛出工具未实现异常
        raise ValueError(
            f"未实现工具：{tool_name}"
        )

    # ========================================================
    # 16. 内部方法：统一记录工具调用日志并返回结果
    # ========================================================

    def _log_and_return(
        self,

        # 调用的工具名称
        tool_name: str,

        # 调用工具时传入的参数
        arguments: dict,

        # 工具是否执行成功
        success: bool,

        # 工具执行结果，默认为 None
        result=None,

        # 错误信息
        # str | None 表示该参数可以是字符串，也可以是 None
        error_message: str | None = None,

        # 用户 ID
        user_id: str = "anonymous",

        # 租户 ID
        tenant_id: str = "tenant_001",

        # 是否已经确认
        confirmed: bool = False,

    ) -> dict:

        # 创建一个工具调用日志对象
        # 将本次工具调用的相关信息统一封装起来
        log = EnterpriseToolCallLog(

            # 工具名称
            tool_name=tool_name,

            # 工具调用参数
            arguments=arguments,

            # 是否成功
            success=success,

            # 业务执行结果
            result=result,

            # 异常或错误信息
            error_message=error_message,

            # 调用者 ID
            user_id=user_id,

            # 租户 ID
            tenant_id=tenant_id,

            # 确认状态
            confirmed=confirmed,
        )

        # 将本次调用日志追加到内存日志列表中
        self.logs.append(log)

        # 将日志数据类对象转换成字典
        # 作为本次工具调用的最终返回结果
        return asdict(log)


# ============================================================
# 17. 创建全局 MCP 本地注册中心实例
# ============================================================

# 当 Python 导入当前模块时，会创建一个注册中心实例
#
# 其他模块可以直接导入 enterprise_mcp_registry 使用
# 无需每次调用工具时都重新创建注册中心对象
#
# 同一进程中引用此对象的模块可以共享工具配置和调用日志
enterprise_mcp_registry = EnterpriseMCPLocalRegistry()