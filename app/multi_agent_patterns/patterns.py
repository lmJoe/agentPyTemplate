# 导入各流程需要使用的 Agent
from app.multi_agent_patterns.agents import (
    CustomerServiceAgent,
    DataPatternAgent,
    JudgePatternAgent,
    LogisticsSpecialistAgent,
    RefundSpecialistAgent,
    ResearchPatternAgent,
    ReviewerPatternAgent,
    RiskPatternAgent,
    WriterPatternAgent,
)

# 导入共享黑板，用于在 Agent 之间保存信息
from app.multi_agent_patterns.blackboard import SharedBlackboard

# 导入协作模式、Agent 输出、Agent 角色和流程结果的数据结构
from app.multi_agent_patterns.schemas import (
    CollaborationPattern,
    PatternAgentOutput,
    PatternAgentRole,
    PatternRunResult,
)

# 实现了六种多智能体协作流程。每个流程类都提供 run(user_goal) 方法，按既定顺序调用 Agent，最后返回统一的 PatternRunResult。
# 六个流程类的主要区别如下。
# | 流程类 | 执行方式 |
# |---|---|
# | `PipelinePatternRunner` | 按研究、数据分析、写作、审查的顺序执行 |
# | `ParallelWorkersPatternRunner` | 分别调用研究、数据和风险 Agent，再交给写作 Agent 汇总 |
# | `BlackboardPatternRunner` | 将结果写入共享黑板，并把黑板内容提供给写作 Agent |
# | `DebatePatternRunner` | 依次生成方案、风险提示、审查意见和裁决 |
# | `HandoffPatternRunner` | 从客服开始，根据 `handoff_to` 转交专员 |
# | `SupervisorPatternRunner` | 复用流水线，并添加主管模式的标记和说明 |

class PipelinePatternRunner:
    """流水线模式：研究、分析、写作、审查依次执行。"""

    def __init__(self):
        # 创建流水线中需要使用的 Agent
        self.research = ResearchPatternAgent()
        self.data = DataPatternAgent()
        self.writer = WriterPatternAgent()
        self.reviewer = ReviewerPatternAgent()

    def run(
        self,
        user_goal: str,  # 用户的任务目标
    ) -> PatternRunResult:
        # trace 记录流程执行过程
        trace = ["Pipeline 开始执行。"]

        # outputs 按执行顺序保存各 Agent 的结果
        outputs: list[PatternAgentOutput] = []

        # 第一步：研究 Agent 整理资料
        research = self.research.run(user_goal)
        outputs.append(research)
        trace.append("Research Agent 完成。")

        # 第二步：将研究结果作为上下文传给数据分析 Agent
        data = self.data.run(user_goal, research.details)
        outputs.append(data)
        trace.append("Data Agent 完成。")

        # 第三步：将研究和分析结果拼接后传给写作 Agent
        writer_context = research.details + "\n\n" + data.details
        draft = self.writer.run(user_goal, writer_context)
        outputs.append(draft)
        trace.append("Writer Agent 完成。")

        # 第四步：审查 Agent 检查报告草稿
        review = self.reviewer.run(user_goal, draft.details)
        outputs.append(review)
        trace.append("Reviewer Agent 完成。")

        # 将各 Agent 的结果合并成最终文本
        final_answer = self._merge(user_goal, outputs)

        # 返回本次流程的统一结果
        return PatternRunResult(
            pattern=CollaborationPattern.PIPELINE,
            user_goal=user_goal,
            final_answer=final_answer,
            agent_outputs=outputs,
            trace=trace,
        )

    def _merge(
        self,
        user_goal: str,
        outputs: list[PatternAgentOutput],
    ) -> str:
        """把用户目标和各 Agent 的详细结果拼接为文本。"""

        lines = [
            "# Pipeline 模式执行结果",
            "",
            f"用户目标：{user_goal}",
            "",
        ]

        # 按 Agent 角色分别展示输出
        for output in outputs:
            lines.extend([
                f"## {output.role.value}",
                output.details,
                "",
            ])

        return "\n".join(lines)


class ParallelWorkersPatternRunner:
    """并行工作者模式的教学示例。"""

    def __init__(self):
        # 三个工作者分别负责研究、数据分析和风险分析
        self.research = ResearchPatternAgent()
        self.data = DataPatternAgent()
        self.risk = RiskPatternAgent()

        # 写作 Agent 汇总工作者的结果
        self.writer = WriterPatternAgent()

    def run(
        self,
        user_goal: str,
    ) -> PatternRunResult:
        trace = ["Parallel Workers 开始执行。"]

        # 教学版通过同步调用模拟三个独立工作者。
        # 这三个调用实际上按顺序执行。
        research = self.research.run(user_goal)
        data = self.data.run(user_goal)
        risk = self.risk.run(user_goal)

        trace.append("Research / Data / Risk 三个 Worker 已并行模拟完成。")

        # 汇总三个工作者的详细结果
        context = "\n\n".join([
            research.details,
            data.details,
            risk.details,
        ])

        # 写作 Agent 根据汇总的上下文生成草稿
        writer = self.writer.run(user_goal, context)
        trace.append("Aggregator / Writer 已完成结果汇总。")

        outputs = [research, data, risk, writer]

        return PatternRunResult(
            pattern=CollaborationPattern.PARALLEL,
            user_goal=user_goal,
            final_answer=self._merge(user_goal, outputs),
            agent_outputs=outputs,
            trace=trace,
        )

    def _merge(
        self,
        user_goal: str,
        outputs: list[PatternAgentOutput],
    ) -> str:
        """将所有工作者和写作 Agent 的结果拼接成文本。"""

        return (
            "# Parallel Workers 模式执行结果\n\n"
            f"用户目标：{user_goal}\n\n"
            + "\n\n".join(
                f"## {output.role.value}\n{output.details}"
                for output in outputs
            )
        )


class BlackboardPatternRunner:
    """黑板模式：各 Agent 通过共享黑板保存和读取信息。"""

    def __init__(self):
        # 创建供该 Runner 实例使用的共享黑板
        self.blackboard = SharedBlackboard()

        self.research = ResearchPatternAgent()
        self.data = DataPatternAgent()
        self.risk = RiskPatternAgent()
        self.writer = WriterPatternAgent()
        self.reviewer = ReviewerPatternAgent()

    def run(
        self,
        user_goal: str,
    ) -> PatternRunResult:
        trace = ["Blackboard 模式开始执行。"]

        # 研究 Agent 执行后，将结果写入黑板
        research = self.research.run(user_goal)
        self.blackboard.write(
            key="research_notes",
            author=research.role,
            content=research.details,
        )
        trace.append("Research Agent 写入 research_notes。")

        # 数据分析 Agent 将结果写入黑板
        data = self.data.run(user_goal)
        self.blackboard.write(
            key="data_findings",
            author=data.role,
            content=data.details,
        )
        trace.append("Data Agent 写入 data_findings。")

        # 风险分析 Agent 将结果写入黑板
        risk = self.risk.run(user_goal)
        self.blackboard.write(
            key="risk_analysis",
            author=risk.role,
            content=risk.details,
        )
        trace.append("Risk Agent 写入 risk_analysis。")

        # 将当前黑板内容导出为文本，作为写作上下文
        context = self.blackboard.export_context()
        writer = self.writer.run(user_goal, context)

        # 将写作 Agent 的报告草稿写回黑板
        self.blackboard.write(
            key="draft_report",
            author=writer.role,
            content=writer.details,
        )
        trace.append("Writer Agent 读取 Blackboard 并写入 draft_report。")

        # 审查 Agent 检查报告草稿，并将审查意见写入黑板
        review = self.reviewer.run(user_goal, writer.details)
        self.blackboard.write(
            key="review_comments",
            author=review.role,
            content=review.details,
        )
        trace.append("Reviewer Agent 写入 review_comments。")

        outputs = [research, data, risk, writer, review]

        return PatternRunResult(
            pattern=CollaborationPattern.BLACKBOARD,
            user_goal=user_goal,
            # 最终答案包含黑板上的全部文本
            final_answer=(
                "# Blackboard 模式执行结果\n\n"
                + self.blackboard.export_context()
            ),
            agent_outputs=outputs,
            # 同时返回黑板中的结构化数据
            blackboard_items=self.blackboard.list_items(),
            trace=trace,
        )


class DebatePatternRunner:
    """辩论与审查模式的教学示例。"""

    def __init__(self):
        self.writer = WriterPatternAgent()
        self.risk = RiskPatternAgent()
        self.reviewer = ReviewerPatternAgent()
        self.judge = JudgePatternAgent()

    def run(
        self,
        user_goal: str,
    ) -> PatternRunResult:
        trace = ["Debate 模式开始执行。"]

        # 写作 Agent 先提出方案
        proposal = self.writer.run(
            user_goal,
            "请给出一个正向方案。",
        )
        trace.append("Writer Agent 提出方案。")

        # 将方案传给风险分析 Agent
        risk = self.risk.run(
            user_goal,
            proposal.details,
        )
        trace.append("Risk Agent 提出风险。")

        # 将方案和风险信息一起传给审查 Agent
        review = self.reviewer.run(
            user_goal,
            proposal.details + "\n\n" + risk.details,
        )
        trace.append("Reviewer Agent 审查方案。")

        # 整合方案、风险和审查意见，作为裁决上下文
        judge_context = "\n\n".join([
            proposal.details,
            risk.details,
            review.details,
        ])

        judge = self.judge.run(
            user_goal,
            judge_context,
        )
        trace.append("Judge Agent 完成裁决。")

        outputs = [proposal, risk, review, judge]

        return PatternRunResult(
            pattern=CollaborationPattern.DEBATE,
            user_goal=user_goal,
            # 按顺序展示方案、风险、审查和裁决结果
            final_answer=(
                "# Debate / Critic 模式执行结果\n\n"
                + "\n\n".join(
                    f"## {output.role.value}\n{output.details}"
                    for output in outputs
                )
            ),
            agent_outputs=outputs,
            trace=trace,
        )


class HandoffPatternRunner:
    """任务交接模式：根据 Agent 输出决定下一个接手角色。"""

    def __init__(self):
        # 建立角色到 Agent 实例的映射，方便根据角色查找 Agent
        self.agents = {
            PatternAgentRole.CUSTOMER_SERVICE: CustomerServiceAgent(),
            PatternAgentRole.REFUND_SPECIALIST: RefundSpecialistAgent(),
            PatternAgentRole.LOGISTICS_SPECIALIST: LogisticsSpecialistAgent(),
        }

    def run(
        self,
        user_goal: str,
    ) -> PatternRunResult:
        trace = ["Handoff 模式开始执行。"]
        outputs: list[PatternAgentOutput] = []

        # 默认先由客服 Agent 接收问题
        active_role = PatternAgentRole.CUSTOMER_SERVICE

        # 限制最多执行三步，避免交接过程无限循环
        max_steps = 3

        for step in range(max_steps):
            # 根据当前角色查找并调用对应 Agent
            agent = self.agents[active_role]
            output = agent.run(user_goal)
            outputs.append(output)

            trace.append(
                f"step={step + 1}，{active_role.value} 执行完成。"
            )

            # 如果指定了交接对象，则切换角色并进入下一轮
            if output.handoff_to:
                trace.append(
                    f"{active_role.value} handoff_to {output.handoff_to.value}"
                )
                active_role = output.handoff_to
                continue

            # 没有交接对象时，结束流程
            break

        return PatternRunResult(
            pattern=CollaborationPattern.HANDOFF,
            user_goal=user_goal,
            final_answer=(
                "# Handoff 模式执行结果\n\n"
                + "\n\n".join(
                    f"## {output.role.value}\n{output.details}"
                    for output in outputs
                )
            ),
            agent_outputs=outputs,
            trace=trace,
        )


class SupervisorPatternRunner:
    """主管模式的简化示例，内部复用流水线流程。"""

    def __init__(self):
        # 创建已有的流水线 Runner
        self.pipeline = PipelinePatternRunner()

    def run(
        self,
        user_goal: str,
    ) -> PatternRunResult:
        # 执行流水线，并在其结果上添加主管模式说明
        result = self.pipeline.run(user_goal)

        # 将结果的模式标记改为 SUPERVISOR
        result.pattern = CollaborationPattern.SUPERVISOR

        # 在执行轨迹开头插入主管模式的说明
        result.trace.insert(0, "Supervisor 先拆解任务，再按计划调度 Worker。")

        # 在流水线结果前添加主管模式说明
        result.final_answer = (
            "# Supervisor 模式执行结果\n\n"
            "Supervisor 负责拆解任务、选择 Worker、控制上下文、收集结果和最终汇总。\n\n"
            + result.final_answer
        )
        return result