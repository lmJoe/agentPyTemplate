# ============================================================
# 1. 导入企业级 MCP 本地注册中心实例
# ============================================================

# enterprise_mcp_registry 是在 local_registry.py 中
# 已经创建好的 EnterpriseMCPLocalRegistry 实例
#
# 它负责：
# 1. 工具注册与管理
# 2. 工具调用与执行
# 3. 用户角色权限校验
# 4. 高风险操作确认检查
# 5. MCP 资源管理
# 6. Prompt 提示词管理
# 7. 工具调用日志管理
from app.mcp_server_dev.local_registry import enterprise_mcp_registry


# ============================================================
# 2. 定义 MCP Server 开发服务类（Service 层）
# ============================================================

# Service 层负责向上层提供统一的业务调用接口
# FastAPI Router 可以通过该类调用底层注册中心的功能
#
# 当前 Service 主要负责：
# 1. 封装底层 Registry 的调用方法
# 2. 设置部分参数的默认值
# 3. 传递业务参数
# 4. 返回业务执行结果
# 5. 降低 Router 层和 Registry 层之间的直接依赖
class MCPServerDevService:

    # ========================================================
    # 3. 获取 MCP 工具列表
    # ========================================================

    def list_tools(
        self,

        # 当前用户角色
        # 默认角色为 customer_service（客服）
        # 如果调用时没有传入 role，则使用默认值
        role: str = "customer_service",

    ) -> list[dict]:
        """
        根据当前用户角色获取允许使用的 MCP 工具列表。
        """

        # 调用本地注册中心的 list_tools() 方法
        # 注册中心会根据角色过滤没有权限的工具
        #
        # 例如：
        # customer_service 可以查询订单、搜索规则、查询客户
        # admin 除了以上工具，还可以申请退款
        #
        # 返回值是一个列表，每个元素是一个工具信息字典
        return enterprise_mcp_registry.list_tools(role)

    # ========================================================
    # 4. 调用 MCP 工具（核心业务方法）
    # ========================================================

    def call_tool(
        self,

        # 需要调用的工具名称
        # 例如：
        # query_order_status：查询订单
        # search_enterprise_policy：搜索企业规则
        # query_customer_profile：查询客户信息
        # refund_order：申请退款
        tool_name: str,

        # 调用工具时需要传入的参数字典
        #
        # 查询订单示例：
        # {"order_id": "10001"}
        #
        # 申请退款示例：
        # {"order_id": "10001", "reason": "商品质量问题"}
        arguments: dict,

        # 当前用户角色
        # 默认角色为客服
        # 用于注册中心进行角色权限校验
        role: str = "customer_service",

        # 当前调用工具的用户 ID
        # anonymous 表示匿名用户
        # 用于记录工具调用日志，追踪操作人员
        user_id: str = "anonymous",

        # 当前用户所属的租户 ID
        # tenant_001 表示默认租户
        # 当前注册中心主要使用该字段记录调用来源
        tenant_id: str = "tenant_001",

        # 是否已经完成操作确认
        #
        # False：尚未确认
        # True：已经确认
        #
        # 对于退款等高风险工具
        # 注册中心会检查该参数
        confirmed: bool = False,

    ) -> dict:
        """
        调用指定的 MCP 工具，并返回工具调用记录及执行结果。
        """

        # 调用本地注册中心的 call_tool() 方法
        #
        # 将 Service 层接收到的参数传递给 Registry 层
        #
        # Registry 层负责：
        # 1. 检查工具是否存在
        # 2. 检查用户角色是否拥有调用权限
        # 3. 判断是否属于高风险工具
        # 4. 检查高风险操作是否已经确认
        # 5. 执行具体业务逻辑
        # 6. 捕获工具执行异常
        # 7. 记录工具调用日志
        # 8. 返回调用结果

        return enterprise_mcp_registry.call_tool(

            # 将工具名称传递给注册中心
            tool_name=tool_name,

            # 将工具调用参数传递给注册中心
            arguments=arguments,

            # 将用户角色传递给注册中心
            role=role,

            # 将用户 ID 传递给注册中心
            user_id=user_id,

            # 将租户 ID 传递给注册中心
            tenant_id=tenant_id,

            # 将确认状态传递给注册中心
            confirmed=confirmed,
        )

    # ========================================================
    # 5. 获取 MCP 资源列表
    # ========================================================

    def list_resources(
        self,

        # 当前用户角色
        # 默认值为 customer_service（客服）
        role: str = "customer_service",

    ) -> list[dict]:
        """
        根据用户角色获取允许访问的 MCP 资源列表。
        """

        # 调用注册中心的 list_resources() 方法
        #
        # 注册中心会根据角色过滤资源
        # 返回当前角色拥有读取权限的资源元数据
        #
        # 例如：
        # policy://refund      退款规则
        # policy://logistics   物流规则
        #
        # 这里返回资源的描述信息，不包含实际文档正文
        return enterprise_mcp_registry.list_resources(role)

    # ========================================================
    # 6. 读取指定的 MCP 资源
    # ========================================================

    def read_resource(
        self,

        # 资源的唯一标识 URI
        #
        # 例如：
        # policy://refund      读取退款规则
        # policy://logistics   读取物流规则
        uri: str,

        # 当前用户角色
        # 用于判断用户是否拥有该资源的访问权限
        role: str = "customer_service",

    ) -> dict:
        """
        根据资源 URI 和用户角色读取指定的资源内容。
        """

        # 调用注册中心的 read_resource() 方法
        #
        # 注册中心负责：
        # 1. 判断资源是否存在
        # 2. 判断用户是否拥有读取权限
        # 3. 调用知识库系统读取实际文档
        # 4. 将资源元数据与文档内容合并返回
        #
        # 如果资源不存在或没有权限
        # 注册中心抛出的异常会继续向上层传递

        return enterprise_mcp_registry.read_resource(

            # 传递需要读取的资源 URI
            uri=uri,

            # 传递当前用户的角色
            role=role,
        )

    # ========================================================
    # 7. 获取 MCP 提示词模板列表
    # ========================================================

    def list_prompts(self) -> list[dict]:
        """
        获取当前注册中心中所有的 Prompt 提示词模板信息。
        """

        # 调用本地注册中心的 list_prompts() 方法
        #
        # 获取所有已经注册的提示词模板元数据
        #
        # 当前包括：
        # customer_service_reply：客服回复模板
        # refund_review_prompt：退款审核模板
        #
        # 返回模板名称、标题、描述、所需参数等信息
        # 当前方法没有进行角色权限过滤
        return enterprise_mcp_registry.list_prompts()

    # ========================================================
    # 8. 渲染 MCP 提示词模板
    # ========================================================

    def render_prompt(
        self,

        # 需要渲染的提示词模板名称
        #
        # 例如：
        # customer_service_reply
        # refund_review_prompt
        name: str,

        # 提示词模板需要的参数字典
        #
        # 客服回复模板参数示例：
        # {
        #     "question": "我的订单什么时候到？",
        #     "context": "订单已发货，预计明天送达"
        # }
        #
        # 退款审核模板参数示例：
        # {
        #     "order_info": "订单10001，待发货",
        #     "policy": "未发货订单允许申请退款"
        # }
        arguments: dict,

    ) -> str:
        """
        根据模板名称和传入参数生成完整的 Prompt 提示词。
        """

        # 调用注册中心的 render_prompt() 方法
        #
        # 注册中心会根据模板名称找到对应的模板逻辑
        # 然后将 arguments 中的数据填充到模板中
        # 最终返回完整的字符串类型提示词
        #
        # 注意：
        # 这里只负责生成提示词
        # 不会自动调用大模型，也不会自动生成 AI 回复

        return enterprise_mcp_registry.render_prompt(

            # 传递提示词模板名称
            name=name,

            # 传递提示词模板参数
            arguments=arguments,
        )

    # ========================================================
    # 9. 获取 MCP 工具调用日志
    # ========================================================

    def list_logs(self) -> list[dict]:
        """
        获取当前注册中心实例中保存的所有工具调用日志。
        """

        # 调用注册中心的 list_logs() 方法
        #
        # 日志中包含：
        # 1. 工具名称
        # 2. 工具调用参数
        # 3. 工具是否调用成功
        # 4. 工具执行结果
        # 5. 错误信息
        # 6. 用户 ID
        # 7. 租户 ID
        # 8. 操作确认状态
        #
        # 日志可以用于：
        # 1. 排查工具调用异常
        # 2. 查看工具使用情况
        # 3. 追踪用户操作
        # 4. 辅助业务审计
        #
        # 当前方法未进行日志访问权限检查或租户过滤
        return enterprise_mcp_registry.list_logs()


# ============================================================
# 10. 创建全局 Service 服务实例
# ============================================================

# 实例化 MCPServerDevService 类
#
# 当 Python 导入当前模块时，会创建该服务对象
#
# FastAPI Router 或其他业务模块可以直接导入
# mcp_server_dev_service 使用其中的方法
#
# 无需每次请求都手动创建 MCPServerDevService 对象
mcp_server_dev_service = MCPServerDevService()