# 从 schemas.py 中导入多智能体系统需要使用的数据模型
from app.multi_agent_intro.schemas import (
    AgentRole,          # 智能体角色枚举
    MultiAgentTask,     # 子任务数据模型
    ReviewResult,       # 审核结果数据模型
    WorkerAgentResult,  # 工作智能体执行结果数据模型
)


# ============================================================
# 1. 工作智能体基类（父类）
# ============================================================
class BaseWorkerAgent:
    """
    所有工作智能体的公共基类。

    主要作用：
        1. 统一定义智能体的角色属性
        2. 统一定义智能体执行任务的方法
        3. 方便主管智能体统一调度不同类型的智能体
        4. 提高代码的可扩展性和可维护性

    后续可以通过继承该类实现不同功能的智能体，例如：
        ResearchAgent：调研智能体
        DataAnalystAgent：数据分析智能体
        WriterAgent：写作智能体
        ReviewerAgent：审核智能体
    """

    # 声明智能体的角色属性
    # 类型为 AgentRole 枚举
    #
    # 这里只进行了类型声明，没有设置具体的角色值
    # 具体角色由子类赋值
    role: AgentRole

    # 定义工作智能体统一的任务执行方法
    def run(
        self,
        task: MultiAgentTask,  # 当前需要执行的子任务
        context: str,          # 执行任务时需要参考的上下文信息
    ) -> WorkerAgentResult:
        """
        执行指定任务，并返回统一格式的执行结果。

        参数：
            self：
                当前智能体对象本身。

            task：
                当前智能体需要执行的任务，
                包含任务编号、标题、描述、分配角色等信息。

            context：
                执行任务时需要参考的上下文，
                可以包含用户原始需求、其他智能体的执行结果等。

        返回：
            WorkerAgentResult：
                当前智能体执行任务后的结果。

        注意：
            父类只定义统一的方法接口，
            具体执行逻辑需要由子类重写。
        """

        # 主动抛出“方法尚未实现”异常
        #
        # 如果子类没有重写 run() 方法，
        # 调用该方法时就会抛出 NotImplementedError 异常。
        #
        # 用于提醒开发者需要在子类中实现具体业务逻辑。
        raise NotImplementedError


# ============================================================
# 2. 调研智能体（Research Agent）
# ============================================================
class ResearchAgent(BaseWorkerAgent):
    """
    调研智能体，继承 BaseWorkerAgent。

    主要职责：
        1. 收集背景资料
        2. 搜索相关知识
        3. 整理研究结论
        4. 为其他智能体提供参考资料

    当前示例使用预先编写好的固定内容模拟调研结果。

    在实际项目中，可以在这里接入：
        - 大语言模型（LLM）
        - 搜索引擎
        - RAG 知识库
        - MCP 工具
        - 企业内部文档系统
    """

    # 设置当前智能体的角色为调研员
    # 这是一个类属性，所有该类的实例默认共享这个角色值
    role = AgentRole.RESEARCHER

    # 重写父类中的 run() 方法
    # 实现调研智能体自己的任务处理逻辑
    def run(
        self,
        task: MultiAgentTask,  # 当前调研任务
        context: str,          # 任务上下文，当前示例暂未使用
    ) -> WorkerAgentResult:

        # 使用三引号定义多行字符串
        # 模拟智能体完成资料搜索和整理后得到的研究结论
        #
        # 当前没有真正调用大模型，也没有进行网络搜索
        # 无论传入什么任务，都会生成相同的研究内容
        #
        # strip() 用于删除字符串首尾的空格、换行符等空白字符
        details = """
研究结论：
1. 企业 AI Agent 正在从单点问答走向工作流自动化。
2. 复杂任务通常需要规划、工具调用、知识库检索和结果审查。
3. Multi-Agent 适合把研究、分析、写作、审查拆开处理。
4. MCP 可以为不同 Agent 提供标准化企业工具。
""".strip()

        # 将调研结果封装成统一的 WorkerAgentResult 对象
        # 方便 Supervisor 或其他智能体读取和处理
        return WorkerAgentResult(

            # 当前执行任务的智能体角色
            # 此处等于 AgentRole.RESEARCHER
            agent_role=self.role,

            # 获取当前任务编号
            # 用于将执行结果与原始任务关联起来
            task_id=task.task_id,

            # 表示任务执行成功
            # 当前为模拟执行，因此固定返回 True
            success=True,

            # 简短的执行结果摘要
            # 方便主管智能体快速了解任务完成情况
            summary="Research Agent 已完成背景资料整理。",

            # 完整的研究结论
            # 后续写作智能体可以使用这些内容生成报告
            details=details,

            # warnings 没有显式传入
            # 因此使用 schemas.py 中定义的默认空列表 []
        )


# ============================================================
# 3. 数据分析智能体（Data Analyst Agent）
# ============================================================
class DataAnalystAgent(BaseWorkerAgent):
    """
    数据分析智能体，继承 BaseWorkerAgent。

    主要职责：
        1. 读取业务数据
        2. 清洗和整理数据
        3. 计算业务指标
        4. 分析异常数据
        5. 输出数据分析结论

    当前示例使用固定文本模拟数据分析思路。

    在实际项目中，可以接入：
        - MySQL 数据库
        - PostgreSQL 数据库
        - Pandas 数据分析工具
        - Excel 文件
        - SQL 查询工具
        - MCP 数据服务
    """

    # 设置当前智能体的角色为数据分析师
    role = AgentRole.DATA_ANALYST

    # 重写父类中的 run() 方法
    def run(
        self,
        task: MultiAgentTask,  # 当前数据分析任务
        context: str,          # 上下文信息，当前示例暂未使用
    ) -> WorkerAgentResult:

        # 模拟数据分析智能体生成的数据分析结论
        #
        # 当前只是返回预先定义好的分析思路
        # 尚未读取真实业务数据，也没有进行实际的指标计算
        details = """
数据分析结论：
1. 如果任务涉及多个指标，建议先拆成收入、订单、客户、转化四类指标。
2. 异常分析需要对比环比、同比、渠道、客户分层。
3. 经营分析报告不能只给结论，还要保留指标口径和数据来源。
4. 数据 Agent 适合只负责数据读取、清洗、计算和异常定位。
""".strip()

        # 将数据分析结果封装成统一的数据模型
        return WorkerAgentResult(

            # 当前智能体角色为数据分析师
            agent_role=self.role,

            # 当前正在执行的任务编号
            task_id=task.task_id,

            # 模拟任务执行成功
            success=True,

            # 数据分析结果摘要
            summary="Data Analyst Agent 已完成指标分析思路。",

            # 完整的数据分析内容
            details=details,
        )


# ============================================================
# 4. 写作智能体（Writer Agent）
# ============================================================
class WriterAgent(BaseWorkerAgent):
    """
    写作智能体，继承 BaseWorkerAgent。

    主要职责：
        1. 接收用户的原始需求
        2. 接收调研智能体的研究结果
        3. 接收数据分析智能体的分析结果
        4. 整理已有资料
        5. 生成报告草稿

    写作智能体可以通过 context 参数，
    获取前面其他智能体执行任务后产生的信息。

    当前示例使用固定报告模板，并附加部分上下文内容。
    """

    # 设置当前智能体的角色为写作者
    role = AgentRole.WRITER

    # 重写父类中的 run() 方法
    def run(
        self,
        task: MultiAgentTask,  # 当前写作任务
        context: str,          # 前面其他智能体提供的上下文信息
    ) -> WorkerAgentResult:

        # 使用 f-string 格式化字符串
        # 可以通过 {} 将 Python 变量或表达式嵌入字符串中
        #
        # context[:500] 表示：
        # 从上下文字符串的开头截取最多 500 个字符
        #
        # 如果上下文不足 500 个字符，则返回全部内容
        #
        # 这样做可以限制附加到报告中的上下文长度，
        # 避免生成的报告包含过多参考内容。
        #
        # 注意：这里截取的是字符数量，不是大模型的 Token 数量。
        #
        # 当前使用固定报告模板，
        # context 仅被附加到报告末尾。
        details = f"""
报告草稿：
基于当前任务目标和已有分析结果，本报告建议采用以下结构：

一、任务背景
说明为什么需要 Multi-Agent。

二、核心问题
单 Agent 在复杂任务中容易遇到上下文污染、工具选择混乱、任务遗漏和缺少审查。

三、解决方案
通过 Supervisor 拆解任务，并让 Research、Data、Writer、Reviewer 等 Agent 分工协作。

四、落地建议
简单任务不要滥用 Multi-Agent；复杂任务要设计角色、权限、上下文和 Trace。

参考上下文：
{context[:500]}
""".strip()

        # 返回写作智能体的执行结果
        return WorkerAgentResult(

            # 当前智能体角色为写作者
            agent_role=self.role,

            # 当前写作任务编号
            task_id=task.task_id,

            # 模拟写作任务执行成功
            success=True,

            # 写作任务执行摘要
            summary="Writer Agent 已完成报告草稿。",

            # 完整的报告草稿
            # 后续可以交给 ReviewerAgent 进行审核
            details=details,
        )


# ============================================================
# 5. 审核智能体（Reviewer Agent）
# ============================================================
class ReviewerAgent(BaseWorkerAgent):
    """
    审核智能体，继承 BaseWorkerAgent。

    主要职责：
        1. 检查最终报告是否完整
        2. 检查报告是否包含关键内容
        3. 发现报告中存在的问题
        4. 提供修改建议
        5. 判断报告是否通过审核

    当前采用基于关键词匹配的规则审核方式。

    在实际项目中，可以接入大语言模型进行语义审核，
    判断回答的准确性、完整性、逻辑性和相关性。

    注意：
        当前类实现的是 review() 方法，
        没有重写父类的 run() 方法。

        因此调用审核智能体时应该使用 review()。
    """

    # 设置当前智能体的角色为审核员
    role = AgentRole.REVIEWER

    # 定义审核方法
    def review(
        self,
        final_draft: str,  # 需要审核的最终报告草稿
    ) -> ReviewResult:
        """
        对写作智能体生成的报告草稿进行审核。

        参数：
            final_draft：
                写作智能体生成的报告内容。

        返回：
            ReviewResult：
                包含是否审核通过、问题列表、修改建议列表。
        """

        # 初始化问题列表
        # 用于记录报告中影响审核通过的问题
        #
        # list[str] 表示这是一个字符串列表
        issues: list[str] = []

        # 初始化修改建议列表
        # 用于记录可以进一步优化的地方
        #
        # 即使报告通过审核，也可以存在修改建议
        suggestions: list[str] = []

        # ----------------------------------------------------
        # 审核规则 1：检查是否包含“单 Agent”
        # ----------------------------------------------------

        # not in 用于判断指定字符串是否不存在于目标字符串中
        #
        # 如果报告中没有出现“单 Agent”，
        # 就记录一条问题并提供修改建议
        if "单 Agent" not in final_draft:

            # 向问题列表中追加一个问题
            issues.append("报告没有说明单 Agent 的问题。")

            # 向建议列表中追加一条修改建议
            suggestions.append("补充单 Agent 的局限。")

        # ----------------------------------------------------
        # 审核规则 2：检查是否包含“Multi-Agent”
        # ----------------------------------------------------

        # 如果报告中没有出现“Multi-Agent”，
        # 就记录一个影响审核通过的问题
        if "Multi-Agent" not in final_draft:

            # 记录报告存在的问题
            issues.append("报告没有明确解释 Multi-Agent 的价值。")

            # 提供对应的修改建议
            suggestions.append("补充 Multi-Agent 的定义和适用场景。")

        # ----------------------------------------------------
        # 审核规则 3：检查是否包含“Trace”
        # ----------------------------------------------------

        # Trace 在这里表示执行轨迹，
        # 可用于记录多智能体系统的执行步骤和调用过程
        #
        # 如果报告中没有出现 Trace，
        # 只提供优化建议，不记录为必须修改的问题
        if "Trace" not in final_draft:

            # 这里只添加到 suggestions，没有添加到 issues
            # 因此缺少 Trace 不会直接导致审核失败
            suggestions.append("建议补充 Trace 和可观测性设计。")

        # ----------------------------------------------------
        # 返回最终审核结果
        # ----------------------------------------------------

        # 将审核结论、问题列表和修改建议封装成 ReviewResult 对象
        return ReviewResult(

            # len(issues) 获取问题列表中的元素数量
            #
            # 如果问题数量等于 0：
            #     passed = True，审核通过
            #
            # 如果问题数量大于 0：
            #     passed = False，审核失败
            #
            # 注意：是否通过只取决于 issues，
            # 不取决于 suggestions 的数量
            passed=len(issues) == 0,

            # 返回审核过程中发现的所有问题
            issues=issues,

            # 返回审核过程中生成的所有修改建议
            suggestions=suggestions,
        )