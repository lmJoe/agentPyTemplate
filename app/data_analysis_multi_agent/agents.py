from collections import defaultdict

from app.data_analysis_multi_agent.data_loader import SalesDataLoader
from app.data_analysis_multi_agent.schemas import (
    AgentStepResult,
    AnalysisReview,
    BusinessInsight,
    ChartSpec,
    DataAnalysisAgentRole,
    DataAnalysisTaskStatus,
    DataQualityReport,
    MetricSummary,
    SalesRecord,
)

# 代码实现了数据分析流程中的六个智能体：数据加载、指标计算、业务洞察、图表生成、报告写作和结果审核。每个智能体的 run() 方法都会返回 AgentStepResult，方便上层统一获取执行状态和输出。


class DataAgent:
    """数据智能体：负责加载销售数据，并检查必需字段。"""

    # 标识当前智能体的角色
    role = DataAnalysisAgentRole.DATA

    def __init__(self):
        # 创建数据加载器，供后续读取 CSV 使用
        self.loader = SalesDataLoader()

    def run(
        self,
        csv_text: str | None,
        use_sample_data: bool,
    ) -> AgentStepResult:
        """
        加载用户提供的 CSV，或在需要时加载示例数据。

        优先级：非空的 csv_text > 示例数据。
        """
        try:
            if csv_text:
                # 用户提供了非空 CSV 文本，优先使用用户数据
                records, quality = self.loader.load_from_text(csv_text)
            elif use_sample_data:
                # 没有提供 CSV，且允许使用示例数据
                records, quality = self.loader.load_sample()
            else:
                # 两种数据来源都不可用
                return AgentStepResult(
                    role=self.role,
                    status=DataAnalysisTaskStatus.FAILED,
                    summary="没有提供 CSV 数据，也没有启用示例数据。",
                    error_message="missing_data",
                )

            if quality.missing_fields:
                # CSV 缺少必需的表头字段，返回失败结果
                return AgentStepResult(
                    role=self.role,
                    status=DataAnalysisTaskStatus.FAILED,
                    summary="CSV 字段不完整。",
                    output={
                        "records": records,
                        "quality": quality,
                    },
                    error_message=f"missing_fields={quality.missing_fields}",
                )

            # 将成功解析的记录和质量报告一起返回
            return AgentStepResult(
                role=self.role,
                status=DataAnalysisTaskStatus.SUCCESS,
                summary=f"Data Agent 已读取 {quality.row_count} 行销售数据。",
                output={
                    "records": records,
                    "quality": quality,
                },
            )
        except Exception as exc:
            # 将加载过程中的异常转换成统一的失败结果
            return AgentStepResult(
                role=self.role,
                status=DataAnalysisTaskStatus.FAILED,
                summary="Data Agent 读取数据失败。",
                error_message=str(exc),
            )


class MetricAgent:
    """指标智能体：计算销售汇总指标和分组收入。"""

    role = DataAnalysisAgentRole.METRIC

    def run(
        self,
        records: list[SalesRecord],
    ) -> AgentStepResult:
        """接收销售记录，返回 MetricSummary。"""

        if not records:
            # 没有数据时无法计算指标
            return AgentStepResult(
                role=self.role,
                status=DataAnalysisTaskStatus.FAILED,
                summary="没有可分析的数据。",
                error_message="empty_records",
            )

        # 分别汇总所有记录中的收入、订单、访客、广告支出和退款
        total_revenue = sum(item.revenue for item in records)
        total_orders = sum(item.orders for item in records)
        total_visitors = sum(item.visitors for item in records)
        total_ad_spend = sum(item.ad_spend for item in records)
        total_refunds = sum(item.refunds for item in records)

        # 按月份、渠道和产品分别汇总收入
        monthly_revenue = self._group_sum(
            records,
            key="month",
            value="revenue",
        )
        channel_revenue = self._group_sum(
            records,
            key="channel",
            value="revenue",
        )
        product_revenue = self._group_sum(
            records,
            key="product",
            value="revenue",
        )

        # 构造指标汇总对象；分母为 0 时返回 0，避免除零错误
        metrics = MetricSummary(
            total_revenue=round(total_revenue, 2),
            total_orders=total_orders,
            total_visitors=total_visitors,
            total_ad_spend=round(total_ad_spend, 2),
            total_refunds=total_refunds,

            # 转化率 = 订单数 / 访客数
            conversion_rate=round(total_orders / total_visitors, 4)
            if total_visitors else 0,

            # 平均订单金额 = 总收入 / 总订单数
            average_order_value=round(total_revenue / total_orders, 2)
            if total_orders else 0,

            # 此处使用的公式是总收入 / 广告支出
            ad_roi=round(total_revenue / total_ad_spend, 2)
            if total_ad_spend else 0,

            # 退款率 = 退款订单数 / 总订单数
            refund_rate=round(total_refunds / total_orders, 4)
            if total_orders else 0,

            monthly_revenue=monthly_revenue,
            channel_revenue=channel_revenue,
            product_revenue=product_revenue,
        )

        return AgentStepResult(
            role=self.role,
            status=DataAnalysisTaskStatus.SUCCESS,
            summary="Metric Agent 已完成核心指标计算。",
            output=metrics,
        )

    def _group_sum(
        self,
        records: list[SalesRecord],
        key: str,
        value: str,
    ) -> dict[str, float]:
        """按指定属性分组，并对另一个数值属性求和。"""

        # 新分组首次出现时，默认累计值为 0.0
        result: dict[str, float] = defaultdict(float)

        for item in records:
            # getattr 根据属性名称读取记录中的值
            group_key = getattr(item, key)
            group_value = getattr(item, value)

            # 将当前记录的数值累加到对应分组
            result[group_key] += float(group_value)

        # 转为普通字典，并将各分组结果保留两位小数
        return {
            key: round(value, 2)
            for key, value in result.items()
        }


class InsightAgent:
    """洞察智能体：根据预设规则从指标中生成业务分析。"""

    role = DataAnalysisAgentRole.INSIGHT

    def run(
        self,
        metrics: MetricSummary,
    ) -> AgentStepResult:
        insights: list[BusinessInsight] = []

        # 按月份字符串排序，取最后两个月进行比较
        monthly_items = sorted(
            metrics.monthly_revenue.items()
        )

        if len(monthly_items) >= 2:
            prev_month, prev_revenue = monthly_items[-2]
            current_month, current_revenue = monthly_items[-1]

            # 计算最近两个月的收入变化额和变化率
            change = current_revenue - prev_revenue
            change_rate = change / prev_revenue if prev_revenue else 0

            if change < 0:
                # 最近一个月收入下降，生成高优先级洞察
                insights.append(
                    BusinessInsight(
                        title="最近一个月收入下降",
                        finding=(
                            f"{current_month} 收入为 {current_revenue}，"
                            f"相比 {prev_month} 的 {prev_revenue} 下降 "
                            f"{round(abs(change_rate) * 100, 2)}%。"
                        ),
                        evidence=(
                            f"monthly_revenue={metrics.monthly_revenue}"
                        ),
                        suggestion=(
                            "优先排查收入下降月份的渠道投放、商品转化和退款情况。"
                        ),
                        severity="high",
                    )
                )
            else:
                # 最近一个月收入增长或持平
                insights.append(
                    BusinessInsight(
                        title="最近一个月收入未继续下降",
                        finding=(
                            f"{current_month} 收入相比 {prev_month} 有所提升或持平。"
                        ),
                        evidence=(
                            f"monthly_revenue={metrics.monthly_revenue}"
                        ),
                        suggestion=(
                            "继续观察增长是否稳定，并分析表现较好的渠道。"
                        ),
                        severity="medium",
                    )
                )

        # 分别找到收入最低和最高的渠道
        worst_channel = min(
            metrics.channel_revenue.items(),
            key=lambda item: item[1],
        )
        best_channel = max(
            metrics.channel_revenue.items(),
            key=lambda item: item[1],
        )

        # 生成渠道收入对比洞察
        insights.append(
            BusinessInsight(
                title="渠道收入差异明显",
                finding=(
                    f"收入最高渠道是 {best_channel[0]}，收入 {best_channel[1]}；"
                    f"收入最低渠道是 {worst_channel[0]}，收入 {worst_channel[1]}。"
                ),
                evidence=f"channel_revenue={metrics.channel_revenue}",
                suggestion=(
                    "建议对低收入渠道做转化漏斗拆解，判断是流量不足、转化不足还是客单价不足。"
                ),
                severity="medium",
            )
        )

        # 退款率超过 8% 时，添加高优先级提醒
        if metrics.refund_rate > 0.08:
            insights.append(
                BusinessInsight(
                    title="退款率偏高",
                    finding=(
                        f"整体退款率为 {round(metrics.refund_rate * 100, 2)}%，"
                        "可能影响收入质量和用户满意度。"
                    ),
                    evidence=(
                        f"total_refunds={metrics.total_refunds}, "
                        f"total_orders={metrics.total_orders}"
                    ),
                    suggestion=(
                        "建议重点排查退款集中商品、售后原因和承诺不一致问题。"
                    ),
                    severity="high",
                )
            )

        # 广告收入与广告支出的比值低于 4 时，生成提醒
        if metrics.ad_roi < 4:
            insights.append(
                BusinessInsight(
                    title="广告 ROI 需要关注",
                    finding=(
                        f"整体广告 ROI 为 {metrics.ad_roi}，需要结合投放渠道进一步判断。"
                    ),
                    evidence=(
                        f"total_revenue={metrics.total_revenue}, "
                        f"total_ad_spend={metrics.total_ad_spend}"
                    ),
                    suggestion=(
                        "建议减少低转化投放，优先保留 ROI 高的渠道和素材。"
                    ),
                    severity="medium",
                )
            )

        return AgentStepResult(
            role=self.role,
            status=DataAnalysisTaskStatus.SUCCESS,
            summary=f"Insight Agent 已生成 {len(insights)} 条业务洞察。",
            output=insights,
        )


class ChartAgent:
    """图表智能体：将汇总指标转换成 ECharts 图表配置。"""

    role = DataAnalysisAgentRole.CHART

    def run(
        self,
        metrics: MetricSummary,
    ) -> AgentStepResult:
        # 生成一个折线图和两个柱状图
        charts = [
            self._line_chart(
                chart_id="monthly_revenue",
                title="月度收入趋势",
                data=metrics.monthly_revenue,
            ),
            self._bar_chart(
                chart_id="channel_revenue",
                title="渠道收入对比",
                data=metrics.channel_revenue,
            ),
            self._bar_chart(
                chart_id="product_revenue",
                title="商品收入对比",
                data=metrics.product_revenue,
            ),
        ]

        return AgentStepResult(
            role=self.role,
            status=DataAnalysisTaskStatus.SUCCESS,
            summary=f"Chart Agent 已生成 {len(charts)} 个 ECharts 图表配置。",
            output=charts,
        )

    def _line_chart(
        self,
        chart_id: str,
        title: str,
        data: dict[str, float],
    ) -> ChartSpec:
        """根据字典生成折线图配置。"""

        # 字典的键作为横轴，值作为纵轴数据
        x_data = list(data.keys())
        y_data = list(data.values())

        return ChartSpec(
            chart_id=chart_id,
            title=title,
            chart_type="line",
            option={
                "title": {
                    "text": title,
                },
                "tooltip": {
                    "trigger": "axis",
                },
                "xAxis": {
                    "type": "category",
                    "data": x_data,
                },
                "yAxis": {
                    "type": "value",
                },
                "series": [
                    {
                        "name": "收入",
                        "type": "line",
                        "smooth": True,  # 使用平滑曲线
                        "data": y_data,
                    }
                ],
            },
        )

    def _bar_chart(
        self,
        chart_id: str,
        title: str,
        data: dict[str, float],
    ) -> ChartSpec:
        """根据字典生成柱状图配置。"""

        x_data = list(data.keys())
        y_data = list(data.values())

        return ChartSpec(
            chart_id=chart_id,
            title=title,
            chart_type="bar",
            option={
                "title": {
                    "text": title,
                },
                "tooltip": {
                    "trigger": "axis",
                },
                "xAxis": {
                    "type": "category",
                    "data": x_data,
                },
                "yAxis": {
                    "type": "value",
                },
                "series": [
                    {
                        "name": "收入",
                        "type": "bar",
                        "data": y_data,
                    }
                ],
            },
        )


class WriterAgent:
    """写作智能体：将各步骤结果整理为 Markdown 报告。"""

    role = DataAnalysisAgentRole.WRITER

    def run(
        self,
        user_goal: str,
        quality: DataQualityReport,
        metrics: MetricSummary,
        insights: list[BusinessInsight],
        charts: list[ChartSpec],
    ) -> AgentStepResult:
        # 使用字符串列表逐段构建 Markdown 报告
        lines = [
            "# AI 数据分析 Multi-Agent 报告",
            "",
            "## 一、分析目标",
            "",
            user_goal,
            "",
            "## 二、数据概览",
            "",
            f"- 数据行数：{quality.row_count}",
            f"- 数据质量警告：{quality.warnings or '暂无'}",
            "",
            "## 三、核心指标",
            "",
            f"- 总收入：{metrics.total_revenue}",
            f"- 总订单数：{metrics.total_orders}",
            f"- 总访客数：{metrics.total_visitors}",
            f"- 转化率：{round(metrics.conversion_rate * 100, 2)}%",
            f"- 客单价：{metrics.average_order_value}",
            f"- 广告 ROI：{metrics.ad_roi}",
            f"- 退款率：{round(metrics.refund_rate * 100, 2)}%",
            "",
            "## 四、月度收入趋势",
            "",
            str(metrics.monthly_revenue),
            "",
            "## 五、业务洞察",
            "",
        ]

        # 将每一条洞察写成独立的 Markdown 小节
        for index, insight in enumerate(insights, start=1):
            lines.extend([
                f"### {index}. {insight.title}",
                "",
                f"- 发现：{insight.finding}",
                f"- 依据：{insight.evidence}",
                f"- 建议：{insight.suggestion}",
                f"- 严重级别：{insight.severity}",
                "",
            ])

        lines.extend([
            "## 六、图表清单",
            "",
        ])

        # 列出图表的标识、标题和类型
        for chart in charts:
            lines.append(
                f"- {chart.chart_id}：{chart.title}｜{chart.chart_type}"
            )

        # 这部分建议是预先写好的固定文本
        lines.extend([
            "",
            "## 七、下个月增长建议",
            "",
            "1. 优先优化收入下降明显的渠道，拆解流量、转化率和客单价。",
            "2. 对退款率偏高的商品做售后原因复盘，减少无效承诺和交付偏差。",
            "3. 保留 ROI 较高的投放渠道，降低低效广告预算。",
            "4. 对社群转化表现较好的链路做复用，沉淀标准转化话术和活动节奏。",
            "",
            "## 八、Multi-Agent 分工说明",
            "",
            "本报告由 Data Agent、Metric Agent、Insight Agent、Chart Agent、Writer Agent 和 Reviewer Agent 协作完成。",
        ])

        return AgentStepResult(
            role=self.role,
            status=DataAnalysisTaskStatus.SUCCESS,
            summary="Writer Agent 已生成 Markdown 分析报告。",
            # 用换行符把列表中的各行拼成完整报告
            output="\n".join(lines),
        )


class ReviewerAgent:
    """审核智能体：按预设规则检查报告并生成审核结果。"""

    role = DataAnalysisAgentRole.REVIEWER

    def run(
        self,
        report_markdown: str,
        metrics: MetricSummary,
        insights: list[BusinessInsight],
        charts: list[ChartSpec],
    ) -> AgentStepResult:
        issues: list[str] = []       # 影响审核通过的问题
        suggestions: list[str] = []  # 改进建议
        score = 100                  # 从 100 分开始，按规则扣分

        # 报告中需要出现的章节关键词
        required_sections = [
            "分析目标",
            "数据概览",
            "核心指标",
            "业务洞察",
            "图表清单",
            "增长建议",
        ]

        for section in required_sections:
            if section not in report_markdown:
                # 每缺少一个章节关键词，记录问题并扣 10 分
                issues.append(
                    f"报告缺少章节：{section}"
                )
                score -= 10

        if not insights:
            # 没有业务洞察，记录问题并扣 20 分
            issues.append(
                "报告没有业务洞察。"
            )
            score -= 20

        if not charts:
            # 没有图表时给出建议并扣 5 分
            suggestions.append(
                "建议补充图表配置，方便前端可视化。"
            )
            score -= 5

        if metrics.total_revenue <= 0:
            # 将非正数的总收入视为需要检查的问题
            issues.append(
                "总收入异常，可能数据读取或字段映射有问题。"
            )
            score -= 20

        if "依据" not in report_markdown:
            # 报告中没有出现“依据”时给出提示
            suggestions.append(
                "建议每条结论都带数据依据。"
            )
            score -= 5

        review = AnalysisReview(
            score=max(score, 0),  # 分数最低为 0
            passed=len(issues) == 0,  # 没有 issues 才算通过
            issues=issues,
            suggestions=suggestions or [
                "报告结构完整，可以继续接入真实 CSV 上传和前端图表渲染。"
            ],
        )

        # SUCCESS 表示审核步骤执行成功；
        # 报告是否通过审核应查看 review.passed。
        return AgentStepResult(
            role=self.role,
            status=DataAnalysisTaskStatus.SUCCESS,
            summary=f"Reviewer Agent 已完成审查，score={review.score}。",
            output=review,
        )