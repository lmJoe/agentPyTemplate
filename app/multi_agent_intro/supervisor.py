# 导入各个智能体
from app.multi_agent_intro.agents import (
    DataAnalystAgent,  # 数据分析智能体
    ResearchAgent,     # 调研智能体
    ReviewerAgent,     # 审核智能体
    WriterAgent,       # 写作智能体
)

# 导入运行过程中使用的数据模型和枚举
from app.multi_agent_intro.schemas import (
    AgentMessage,          # 智能体消息
    AgentRole,             # 智能体角色
    MultiAgentRunRequest,  # 运行请求
    MultiAgentRunResult,   # 运行结果
    MultiAgentState,       # 本次运行的共享状态
    MultiAgentTask,        # 子任务
    TaskStatus,            # 子任务状态
)

# 导入任务拆解器
from app.multi_agent_intro.task_decomposer import MultiAgentTaskDecomposer

# 实现了 MultiAgentSupervisor，负责接收用户目标、拆分任务、依次调用工作智能体、汇总结果，并根据请求决定是否审核。


class MultiAgentSupervisor:
    """
    多智能体主管。

    负责组织一次完整的多智能体运行：
    1. 接收用户目标。
    2. 将目标拆分为子任务。
    3. 根据角色选择对应的工作智能体。
    4. 按顺序执行任务并传递已有结果。
    5. 汇总输出，并根据配置进行审核。
    6. 返回最终结果和执行轨迹。
    """

    def __init__(self):
        # 创建任务拆解器，用于将用户目标转换为子任务列表。
        self.decomposer = MultiAgentTaskDecomposer()

        # 创建角色到智能体实例的映射。
        # 后续通过 task.assigned_role 找到负责执行任务的智能体。
        self.workers = {
            AgentRole.RESEARCHER: ResearchAgent(),
            AgentRole.DATA_ANALYST: DataAnalystAgent(),
            AgentRole.WRITER: WriterAgent(),
        }

        # 审核智能体使用 review() 方法，因此单独保存。
        self.reviewer = ReviewerAgent()

    def run(
        self,
        request: MultiAgentRunRequest,
    ) -> MultiAgentRunResult:
        """
        执行一次完整的多智能体流程。

        request 包含用户目标以及是否启用审核。
        返回值包含最终回答、任务、执行结果、审核结果和轨迹。
        """

        # 为本次运行创建独立状态，保存执行过程中的数据。
        state = MultiAgentState(
            user_goal=request.user_goal
        )

        # 记录主管已接收用户目标。
        self._trace(
            state,
            "Supervisor 接收到用户目标。"
        )

        # 调用任务拆解器，并将子任务列表保存到状态中。
        tasks = self.decomposer.decompose(
            request.user_goal
        )
        state.tasks = tasks

        self._trace(
            state,
            f"Supervisor 已拆解任务数量：{len(tasks)}"
        )

        # 按列表顺序逐个执行子任务。
        # 后面的任务可以在上下文中读取前面已经保存的结果。
        for task in tasks:
            self._execute_task(
                state=state,
                task=task,
            )

        # 将任务状态和各智能体的输出汇总为一份草稿。
        final_draft = self._merge_results(
            state
        )

        # 仅在请求启用审核时调用审核智能体。
        if request.enable_review:
            review = self.reviewer.review(final_draft)
            state.review = review

            self._trace(
                state,
                f"Reviewer 审查完成：passed={review.passed}"
            )

            # 如果审核提供了建议，将建议附加到最终草稿。
            if review.suggestions:
                final_draft += "\n\n## Review 建议\n"
                for item in review.suggestions:
                    final_draft += f"- {item}\n"

        # 保存最终回答。
        state.final_answer = final_draft

        # 将内部状态中需要对外返回的内容封装为运行结果。
        return MultiAgentRunResult(
            user_goal=state.user_goal,
            final_answer=state.final_answer,
            tasks=state.tasks,
            worker_results=state.worker_results,
            review=state.review,
            trace=state.trace,
        )

    def _execute_task(
        self,
        state: MultiAgentState,
        task: MultiAgentTask,
    ) -> None:
        """查找工作智能体，执行一个子任务，并更新运行状态。"""

        # 按任务分配的角色查找智能体。
        # 如果字典中没有该角色，get() 返回 None。
        worker = self.workers.get(task.assigned_role)

        if not worker:
            # 找不到对应智能体时，将任务标记为跳过。
            task.status = TaskStatus.SKIPPED
            task.error_message = f"没有找到对应 Agent：{task.assigned_role.value}"

            self._trace(
                state,
                task.error_message,
            )
            return

        # 开始执行，更新任务状态并记录轨迹。
        task.status = TaskStatus.RUNNING

        self._trace(
            state,
            f"开始执行任务：{task.title} -> {task.assigned_role.value}"
        )

        # 组合用户目标、当前任务和已有执行结果，供智能体参考。
        context = self._build_context_for_task(
            state=state,
            task=task,
        )

        try:
            # 调用对应智能体的统一执行方法。
            result = worker.run(
                task=task,
                context=context,
            )

            # 保存智能体的完整执行结果。
            state.worker_results.append(result)

            # 根据执行结果摘要生成一条消息。
            state.messages.append(
                AgentMessage(
                    agent_role=task.assigned_role,
                    content=result.summary,
                    metadata={
                        "task_id": task.task_id,
                    },
                )
            )

            # 当前实现只要 run() 正常返回，就标记任务成功。
            task.status = TaskStatus.SUCCESS
            task.result = result.summary

            self._trace(
                state,
                f"任务执行成功：{task.title}"
            )

        except Exception as exc:
            # 智能体执行过程中抛出异常时，记录失败状态和原因。
            task.status = TaskStatus.FAILED
            task.error_message = str(exc)

            self._trace(
                state,
                f"任务执行失败：{task.title}，原因：{exc}"
            )

    def _build_context_for_task(
        self,
        state: MultiAgentState,
        task: MultiAgentTask,
    ) -> str:
        """为当前任务组合上下文，包含用户目标、任务和已有结果。"""

        # 将此前每个智能体的角色、摘要和详细结果拼接成字符串。
        # join() 使用两个换行符分隔不同的结果。
        previous_results = "\n\n".join(
            f"{result.agent_role.value}：{result.summary}\n{result.details}"
            for result in state.worker_results
        )

        # 生成当前任务的完整上下文。
        # strip() 去掉整个字符串首尾的空白字符。
        return f"""
用户目标：
{state.user_goal}

当前任务：
{task.title}
{task.description}

已有结果：
{previous_results}
""".strip()

    def _merge_results(
        self,
        state: MultiAgentState,
    ) -> str:
        """将任务状态、智能体输出和主管总结合并为 Markdown 文本。"""

        # 先准备报告标题、用户目标和任务列表标题。
        lines = [
            "# Multi-Agent 执行结果",
            "",
            f"用户目标：{state.user_goal}",
            "",
            "## 一、任务拆解",
        ]

        # 为每个任务添加标题、负责角色和执行状态。
        for task in state.tasks:
            lines.append(
                f"- {task.title}｜{task.assigned_role.value}｜{task.status.value}"
            )

        # 添加智能体输出部分的标题。
        lines.extend([
            "",
            "## 二、各 Agent 输出",
        ])

        # 将每个已保存结果的详细内容加入报告。
        for result in state.worker_results:
            lines.extend([
                "",
                f"### {result.agent_role.value}",
                result.details,
            ])

        # 添加固定的主管总结。
        lines.extend([
            "",
            "## 三、Supervisor 总结",
            (
                "这个案例说明，Multi-Agent 的价值不是简单增加 Agent 数量，"
                "而是通过角色分工、上下文隔离、工具权限隔离和审查机制，"
                "提升复杂任务的稳定性和可维护性。"
            ),
        ])

        # 使用换行符将所有行拼成一个字符串并返回。
        return "\n".join(lines)

    def _trace(
        self,
        state: MultiAgentState,
        message: str,
    ) -> None:
        """将一条执行记录追加到本次运行的轨迹中。"""
        state.trace.append(message)