# 从 schemas.py 导入统一的 Agent 输出结构和角色枚举
from app.multi_agent_patterns.schemas import (
    PatternAgentOutput,
    PatternAgentRole,
)

# 定义了九个示例 Agent，分别负责研究、数据分析、写作、审查、风险分析、裁决和客服分流。每个 Agent 都通过 run() 方法返回统一的 PatternAgentOutput。



class ResearchPatternAgent:
    """研究 Agent，提供资料整理示例。"""

    # 当前 Agent 的角色，用于标识输出由谁产生
    role = PatternAgentRole.RESEARCHER

    def run(
        self,
        goal: str,          # 用户目标
        context: str = "",  # 上下文，当前实现中未使用
    ) -> PatternAgentOutput:
        # 返回统一格式的 Agent 输出
        return PatternAgentOutput(
            role=self.role,
            summary="Research Agent 已完成资料整理。",
            details=(
                "研究结论：复杂任务需要角色分工、上下文隔离和结果审查。"
                "如果任务涉及多个资料源，可以先由 Research Agent 整理背景和关键事实。"
            ),
            # 附加信息中记录用户目标
            metadata={
                "goal": goal,
            },
        )


class DataPatternAgent:
    """数据分析 Agent，提供数据分析思路示例。"""

    role = PatternAgentRole.DATA_ANALYST

    def run(
        self,
        goal: str,          # 当前实现中未使用
        context: str = "",  # 当前实现中未使用
    ) -> PatternAgentOutput:
        return PatternAgentOutput(
            role=self.role,
            summary="Data Agent 已完成数据分析思路。",
            details=(
                "数据分析结论：应先确认收入、订单量、转化率、客单价等指标，"
                "再从渠道、客户、产品和时间维度定位异常。"
            ),
        )


class WriterPatternAgent:
    """写作 Agent，根据用户目标和上下文拼接报告草稿。"""

    role = PatternAgentRole.WRITER

    def run(
        self,
        goal: str,          # 用户希望完成的目标
        context: str = "",  # 可传入前面 Agent 的输出
    ) -> PatternAgentOutput:
        return PatternAgentOutput(
            role=self.role,
            summary="Writer Agent 已完成报告草稿。",
            details=(
                "# 报告草稿\n\n"
                f"用户目标：{goal}\n\n"
                "核心内容：基于已有研究和分析结果，整理结构化结论、风险和建议。\n\n"
                # 最多取上下文的前 500 个字符
                f"参考上下文：{context[:500]}"
            ),
        )


class ReviewerPatternAgent:
    """审查 Agent，根据关键词检查上下文。"""

    role = PatternAgentRole.REVIEWER

    def run(
        self,
        goal: str,          # 当前实现中未使用
        context: str = "",  # 需要审查的内容
    ) -> PatternAgentOutput:
        # 收集审查过程中发现的问题
        issues = []

        # 如果上下文中没有“报告”两个字，添加一条提示
        if "报告" not in context:
            issues.append("缺少报告结构。")

        # 如果上下文中没有“风险”两个字，添加一条提示
        if "风险" not in context:
            issues.append("建议补充风险分析。")

        return PatternAgentOutput(
            role=self.role,
            summary="Reviewer Agent 已完成审查。",
            details=(
                "审查结果："
                # 有问题时拼接问题列表，否则返回通过提示
                + ("；".join(issues) if issues else "结构完整，可以交付。")
            ),
            # 将问题列表保存在元数据中，便于后续程序处理
            metadata={
                "issues": issues,
            },
        )


class RiskPatternAgent:
    """风险分析 Agent，提供常见风险的示例说明。"""

    role = PatternAgentRole.RISK_ANALYST

    def run(
        self,
        goal: str,          # 当前实现中未使用
        context: str = "",  # 当前实现中未使用
    ) -> PatternAgentOutput:
        return PatternAgentOutput(
            role=self.role,
            summary="Risk Agent 已完成风险分析。",
            details=(
                "风险分析：需要关注数据口径不一致、来源不足、工具调用失败、"
                "高风险动作缺少审批、多个 Agent 输出冲突等问题。"
            ),
        )


class JudgePatternAgent:
    """裁决 Agent，提供方案选择原则的示例说明。"""

    role = PatternAgentRole.JUDGE

    def run(
        self,
        goal: str,          # 当前实现中未使用
        context: str = "",  # 当前实现中未使用
    ) -> PatternAgentOutput:
        return PatternAgentOutput(
            role=self.role,
            summary="Judge Agent 已完成裁决。",
            details=(
                "综合裁决：优先选择结构清晰、证据充分、风险可控的方案。"
                "如果多个 Agent 输出冲突，应保留依据更充分的一方，并标记不确定点。"
            ),
        )


class CustomerServiceAgent:
    """客服 Agent，根据用户目标中的关键词决定是否交接任务。"""

    role = PatternAgentRole.CUSTOMER_SERVICE

    def run(
        self,
        goal: str,          # 用户提出的问题
        context: str = "",  # 当前实现中未使用
    ) -> PatternAgentOutput:
        # 用户问题包含退款或退货时，交给退款专员
        if "退款" in goal or "退货" in goal:
            return PatternAgentOutput(
                role=self.role,
                summary="客服 Agent 判断需要转交退款专员。",
                details="用户问题涉及退款，转交 Refund Specialist。",
                # 指定接手任务的角色，实际交接需要由调用方处理
                handoff_to=PatternAgentRole.REFUND_SPECIALIST,
            )

        # 用户问题包含物流或快递时，交给物流专员
        if "物流" in goal or "快递" in goal:
            return PatternAgentOutput(
                role=self.role,
                summary="客服 Agent 判断需要转交物流专员。",
                details="用户问题涉及物流，转交 Logistics Specialist。",
                handoff_to=PatternAgentRole.LOGISTICS_SPECIALIST,
            )

        # 没有匹配到上述关键词时，返回普通客服问题的示例结果
        return PatternAgentOutput(
            role=self.role,
            summary="客服 Agent 已直接处理。",
            details="这是普通客服问题，不需要转交。",
        )


class RefundSpecialistAgent:
    """退款专员 Agent，提供固定的退款流程示例说明。"""

    role = PatternAgentRole.REFUND_SPECIALIST

    def run(
        self,
        goal: str,          # 当前实现中未使用
        context: str = "",  # 当前实现中未使用
    ) -> PatternAgentOutput:
        return PatternAgentOutput(
            role=self.role,
            summary="退款专员已处理退款问题。",
            details="退款规则：未发货订单通常可以申请取消并退款；已发货订单需要走售后流程。",
        )


class LogisticsSpecialistAgent:
    """物流专员 Agent，提供固定的物流处理示例说明。"""

    role = PatternAgentRole.LOGISTICS_SPECIALIST

    def run(
        self,
        goal: str,          # 当前实现中未使用
        context: str = "",  # 当前实现中未使用
    ) -> PatternAgentOutput:
        return PatternAgentOutput(
            role=self.role,
            summary="物流专员已处理物流问题。",
            details="物流规则：超过 7 天未更新可以联系人工客服排查；显示签收未收到需要发起快递核查。",
        )