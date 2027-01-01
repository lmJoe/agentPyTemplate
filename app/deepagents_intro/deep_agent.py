# 用于生成唯一任务 ID
import uuid

# 导入任务、执行结果、子 Agent 结果、待办事项及状态等数据模型
from app.deepagents_intro.schemas import (
    AgentTask,
    DeepAgentRunResult,
    SubAgentResult,
    TodoItem,
    TodoStatus,
)

# 导入模拟的调研工具和分析工具
from app.deepagents_intro.tools import (
    MockAnalysisTool,
    MockResearchTool,
)

# 导入简单工作区，用于将任务过程和报告写入文件
from app.deepagents_intro.workspace import SimpleWorkspace


class ResearchSubAgent:
    """负责搜集竞品资料的子 Agent。"""

    def __init__(self):
        # 初始化调研工具；Mock 表示这里通常是模拟实现
        self.search_tool = MockResearchTool()

    def run(
        self,
        task: str,
    ) -> SubAgentResult:
        # 根据任务关键词执行资料搜索
        result = self.search_tool.search(task)

        # 将搜索结果包装为统一的子 Agent 返回格式
        return SubAgentResult(
            agent_name="ResearchSubAgent",
            task=task,
            result=result.output,
        )


class AnalysisSubAgent:
    """负责分析调研资料、提炼趋势的子 Agent。"""

    def __init__(self):
        # 初始化分析工具
        self.analysis_tool = MockAnalysisTool()

    def run(
        self,
        task: str,
        content: str,
    ) -> SubAgentResult:
        # 对调研资料进行分析
        result = self.analysis_tool.analyze(content)

        # 返回统一格式的分析结果
        return SubAgentResult(
            agent_name="AnalysisSubAgent",
            task=task,
            result=result.output,
        )


class WriterSubAgent:
    """负责把调研和分析结果整理成 Markdown 报告的子 Agent。"""

    def run(
        self,
        task: str,
        research_notes: str,
        analysis_notes: str,
    ) -> SubAgentResult:
        # 使用 f-string 将任务、调研资料和分析结论组装为报告
        report = f"""
# AI Agent 平台调研报告

## 一、调研目标

{task}

## 二、资料整理

{research_notes}

## 三、分析结论

{analysis_notes}

## 四、总结

AI Agent 平台正在从简单问答工具，演进为集成 RAG、工具调用、工作流编排、多 Agent 协作、权限控制、日志观测和评估体系的企业级智能应用平台。
"""

        # strip() 去除多行字符串开头和结尾多余的空白字符
        return SubAgentResult(
            agent_name="WriterSubAgent",
            task=task,
            result=report.strip(),
        )


class TeachingDeepAgent:
    """
    教学版 DeepAgent。

    通过一个完整示例模拟复杂 Agent 的典型能力：
    1. Planning：先制定计划
    2. Todo：将计划拆分为待办事项
    3. Workspace：把中间结果持久化到工作区
    4. Sub-Agent：分配调研、分析、写作等子任务
    5. Review：检查报告是否完整
    6. Final Answer：输出最终结果
    """

    def __init__(
        self,
        workspace_dir: str = "data/deep_agent_workspace",
    ):
        # 创建文件工作区，用于保存任务执行过程中的文件
        self.workspace = SimpleWorkspace(workspace_dir)

        # 初始化三个职责不同的子 Agent
        self.research_agent = ResearchSubAgent()
        self.analysis_agent = AnalysisSubAgent()
        self.writer_agent = WriterSubAgent()

    def create_task(
        self,
        user_request: str,
    ) -> AgentTask:
        """根据用户输入创建一个任务对象。"""

        return AgentTask(
            # 生成类似 deep_task_ab12cd34ef56 的唯一任务 ID
            task_id=f"deep_task_{uuid.uuid4().hex[:12]}",

            # 任务的总体目标
            goal="完成复杂调研任务，并输出结构化报告。",

            # 保存用户原始需求
            user_request=user_request,

            # 记录工作区路径
            workspace_dir=str(self.workspace.root_dir),
        )

    def plan(
        self,
        task: AgentTask,
    ) -> list[TodoItem]:
        """将复杂任务拆分为可跟踪的待办步骤。"""

        return [
            TodoItem(
                todo_id="todo_001",
                title="明确用户调研目标",
            ),
            TodoItem(
                todo_id="todo_002",
                title="收集 AI Agent 平台竞品资料",
            ),
            TodoItem(
                todo_id="todo_003",
                title="分析竞品能力和趋势",
            ),
            TodoItem(
                todo_id="todo_004",
                title="生成调研报告初稿",
            ),
            TodoItem(
                todo_id="todo_005",
                title="检查报告结构和遗漏点",
            ),
            TodoItem(
                todo_id="todo_006",
                title="输出最终报告",
            ),
        ]

    def run(
        self,
        user_request: str,
    ) -> DeepAgentRunResult:
        """
        执行完整的 DeepAgent 工作流，并返回最终结果。

        参数：
            user_request：用户提出的调研需求。

        返回：
            DeepAgentRunResult：包含任务信息、Todo 状态、工作区文件、
            最终报告和执行轨迹。
        """

        # trace 用于记录整个任务的关键执行步骤
        trace: list[str] = []

        # 1. 创建任务
        task = self.create_task(user_request)
        trace.append(f"创建任务：{task.task_id}")

        # 2. 生成待办事项列表
        task.todos = self.plan(task)
        trace.append("生成 Todo List")

        # 将初始 Todo 列表写入工作区
        self.workspace.write_file(
            "todos.md",
            self._format_todos(task.todos),
        )
        trace.append("写入 todos.md")

        # 3. 明确任务目标
        self._mark_doing(task.todos, "todo_001")

        # 将原始用户需求写入文件
        self.workspace.write_file(
            "task_goal.md",
            f"# 任务目标\n\n{task.user_request}",
        )

        # 标记该步骤完成，并记录结果
        self._mark_done(
            task.todos,
            "todo_001",
            "已明确用户目标。",
        )
        trace.append("完成目标确认")

        # 4. 调研竞品资料
        self._mark_doing(task.todos, "todo_002")

        # 调用调研子 Agent
        research_result = self.research_agent.run(
            "AI Agent 平台 竞品 调研"
        )

        # 保存调研结果
        self.workspace.write_file(
            "research_notes.md",
            research_result.result,
        )

        self._mark_done(
            task.todos,
            "todo_002",
            "已完成竞品资料收集。",
        )
        trace.append("ResearchSubAgent 完成资料收集")

        # 5. 分析竞品能力和行业趋势
        self._mark_doing(task.todos, "todo_003")

        # 将调研结果传给分析子 Agent
        analysis_result = self.analysis_agent.run(
            task="分析 AI Agent 平台趋势",
            content=research_result.result,
        )

        # 保存分析结果
        self.workspace.write_file(
            "analysis_notes.md",
            analysis_result.result,
        )

        self._mark_done(
            task.todos,
            "todo_003",
            "已完成趋势分析。",
        )
        trace.append("AnalysisSubAgent 完成分析")

        # 6. 撰写报告初稿
        self._mark_doing(task.todos, "todo_004")

        # 将用户需求、调研资料和分析结论整合成报告
        writer_result = self.writer_agent.run(
            task=task.user_request,
            research_notes=research_result.result,
            analysis_notes=analysis_result.result,
        )

        # 保存报告初稿
        self.workspace.write_file(
            "draft_report.md",
            writer_result.result,
        )

        self._mark_done(
            task.todos,
            "todo_004",
            "已生成报告初稿。",
        )
        trace.append("WriterSubAgent 完成报告初稿")

        # 7. 检查报告完整性
        self._mark_doing(task.todos, "todo_005")

        # 对报告标题、竞品内容、趋势总结等进行简单校验
        review_notes = self._review_report(
            writer_result.result
        )

        # 保存检查结果
        self.workspace.write_file(
            "review_notes.md",
            review_notes,
        )

        self._mark_done(
            task.todos,
            "todo_005",
            "已完成报告检查。",
        )
        trace.append("完成报告检查")

        # 8. 生成最终报告
        self._mark_doing(task.todos, "todo_006")

        # 将初稿与自检结果拼接为最终输出
        final_report = (
            writer_result.result
            + "\n\n## 五、自检结果\n\n"
            + review_notes
        )

        # 保存最终报告
        self.workspace.write_file(
            "final_report.md",
            final_report,
        )

        self._mark_done(
            task.todos,
            "todo_006",
            "已输出最终报告。",
        )
        trace.append("输出 final_report.md")

        # 所有步骤完成后，重新写入最终 Todo 状态
        self.workspace.write_file(
            "todos.md",
            self._format_todos(task.todos),
        )

        # 返回完整执行结果
        return DeepAgentRunResult(
            task_id=task.task_id,
            goal=task.goal,
            todos=task.todos,
            workspace_files=self.workspace.list_files(),
            final_answer=final_report,
            trace=trace,
        )

    def _mark_doing(
        self,
        todos: list[TodoItem],
        todo_id: str,
    ) -> None:
        """将指定 Todo 标记为进行中。"""

        for todo in todos:
            if todo.todo_id == todo_id:
                todo.status = TodoStatus.DOING
                return

    def _mark_done(
        self,
        todos: list[TodoItem],
        todo_id: str,
        result: str,
    ) -> None:
        """将指定 Todo 标记为已完成，并写入执行结果。"""

        for todo in todos:
            if todo.todo_id == todo_id:
                todo.status = TodoStatus.DONE
                todo.result = result
                return

    def _format_todos(
        self,
        todos: list[TodoItem],
    ) -> str:
        """将 Todo 列表格式化为 Markdown 文本。"""

        lines = ["# Todo List", ""]

        for todo in todos:
            # 输出每个待办事项的状态、ID 与标题
            lines.append(
                f"- [{todo.status.value}] {todo.todo_id}：{todo.title}"
            )

            # 若任务已产生结果，则额外写入结果
            if todo.result:
                lines.append(
                    f"  - 结果：{todo.result}"
                )

        return "\n".join(lines)

    def _review_report(
        self,
        report: str,
    ) -> str:
        """对报告进行基础完整性检查，并返回 Markdown 格式的检查结果。"""

        checks = []

        # 检查报告是否包含主标题
        if "# AI Agent 平台调研报告" in report:
            checks.append("报告标题完整。")
        else:
            checks.append("缺少报告标题。")

        # 检查是否有竞品相关内容
        if "竞品" in report or "Dify" in report or "Coze" in report:
            checks.append("包含竞品分析内容。")
        else:
            checks.append("竞品分析内容不足。")

        # 检查是否包含趋势或总结
        if "趋势" in report or "总结" in report:
            checks.append("包含趋势总结。")
        else:
            checks.append("缺少趋势总结。")

        # 将检查项转换为 Markdown 无序列表
        return "\n".join(
            f"- {item}"
            for item in checks
        )