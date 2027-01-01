# 导入各个负责具体工作的智能体
from app.data_analysis_multi_agent.agents import (
    ChartAgent,
    DataAgent,
    InsightAgent,
    MetricAgent,
    ReviewerAgent,
    WriterAgent,
)

# 导入请求、结果和各步骤使用的数据类型
from app.data_analysis_multi_agent.schemas import (
    AgentStepResult,
    AnalysisReview,
    BusinessInsight,
    ChartSpec,
    DataAnalysisRunRequest,
    DataAnalysisRunResult,
    DataAnalysisTaskStatus,
    DataQualityReport,
    MetricSummary,
    SalesRecord,
)

# 实现了一个数据分析总控器 DataAnalysisSupervisor。它负责按照固定顺序调用前面定义的各个智能体，记录每一步的结果和执行轨迹，并将所有输出汇总成 DataAnalysisRunResult。


class DataAnalysisSupervisor:
    """数据分析总控器：协调各智能体完成一次分析任务。"""

    def __init__(self):
        # 初始化数据加载智能体
        self.data_agent = DataAgent()

        # 初始化指标计算智能体
        self.metric_agent = MetricAgent()

        # 初始化业务洞察智能体
        self.insight_agent = InsightAgent()

        # 初始化图表生成智能体
        self.chart_agent = ChartAgent()

        # 初始化报告写作智能体
        self.writer_agent = WriterAgent()

        # 初始化报告审核智能体
        self.reviewer_agent = ReviewerAgent()

    def run(
        self,
        request: DataAnalysisRunRequest,
    ) -> DataAnalysisRunResult:
        """
        根据用户请求执行完整的数据分析流程。

        参数：
            request：包含用户目标、CSV 数据和执行选项的请求对象。

        返回：
            DataAnalysisRunResult：包含指标、洞察、图表、报告、
            审核结果、各步骤结果和执行轨迹。
        """

        # 保存适合阅读的流程说明和每一步的执行摘要
        trace: list[str] = []

        # 保存各智能体返回的完整步骤结果
        step_results: list[AgentStepResult] = []

        trace.append(
            "Supervisor 接收到数据分析任务。"
        )

        trace.append(
            "Supervisor 创建执行计划：Data -> Metric -> Insight + Chart -> Writer -> Reviewer。"
        )

        # 第一步：读取 CSV 或示例数据
        data_step = self.data_agent.run(
            csv_text=request.csv_text,
            use_sample_data=request.use_sample_data,
        )

        # 记录数据智能体的完整结果和摘要
        step_results.append(data_step)
        trace.append(data_step.summary)

        if data_step.status != DataAnalysisTaskStatus.SUCCESS:
            # 数据读取失败时终止流程，并返回统一的失败结果
            return self._failed_result(
                request=request,
                step_results=step_results,
                trace=trace,
                error_message=data_step.error_message or "数据读取失败",
            )

        # 从数据智能体的输出中提取销售记录和数据质量报告
        records: list[SalesRecord] = data_step.output["records"]
        quality: DataQualityReport = data_step.output["quality"]

        # 第二步：根据销售记录计算核心指标
        metric_step = self.metric_agent.run(records)

        step_results.append(metric_step)
        trace.append(metric_step.summary)

        if metric_step.status != DataAnalysisTaskStatus.SUCCESS:
            # 指标计算失败时终止流程
            return self._failed_result(
                request=request,
                step_results=step_results,
                trace=trace,
                error_message=metric_step.error_message or "指标计算失败",
            )

        # 获取计算完成的指标汇总
        metrics: MetricSummary = metric_step.output

        # 第三步：根据指标生成业务洞察
        insight_step = self.insight_agent.run(metrics)

        step_results.append(insight_step)
        trace.append(insight_step.summary)

        # 如果输出为空，使用空列表
        insights: list[BusinessInsight] = insight_step.output or []

        # 第四步：根据指标生成图表配置
        chart_step = self.chart_agent.run(metrics)

        step_results.append(chart_step)
        trace.append(chart_step.summary)

        # 如果输出为空，使用空列表
        charts: list[ChartSpec] = chart_step.output or []

        # 第五步：将分析目标、指标、洞察和图表整理成报告
        writer_step = self.writer_agent.run(
            user_goal=request.user_goal,
            quality=quality,
            metrics=metrics,
            insights=insights,
            charts=charts,
        )

        step_results.append(writer_step)
        trace.append(writer_step.summary)

        # 如果写作智能体没有返回内容，则使用空字符串
        report_markdown = writer_step.output or ""

        # 默认没有审核结果
        review: AnalysisReview | None = None

        if request.enable_review:
            # 用户启用了审核时，调用审核智能体
            review_step = self.reviewer_agent.run(
                report_markdown=report_markdown,
                metrics=metrics,
                insights=insights,
                charts=charts,
            )

            step_results.append(review_step)
            trace.append(review_step.summary)

            # 保存审核结果
            review = review_step.output

        trace.append(
            "Supervisor 汇总所有 Agent 输出，生成最终结果。"
        )

        # 将所有分析产物和执行记录封装成最终结果
        return DataAnalysisRunResult(
            user_goal=request.user_goal,
            metrics=metrics,
            insights=insights,
            charts=charts,
            report_markdown=report_markdown,
            review=review,
            step_results=step_results,
            trace=trace,
        )

    def _failed_result(
        self,
        request: DataAnalysisRunRequest,
        step_results: list[AgentStepResult],
        trace: list[str],
        error_message: str,
    ) -> DataAnalysisRunResult:
        """在关键步骤失败时，构造统一格式的失败结果。"""

        # 将终止原因加入执行轨迹
        trace.append(
            f"Supervisor 终止任务：{error_message}"
        )

        # 失败时没有完整的分析结果，但保留已执行的步骤和轨迹
        return DataAnalysisRunResult(
            user_goal=request.user_goal,
            metrics=None,
            insights=[],
            charts=[],
            report_markdown=f"任务执行失败：{error_message}",
            review=None,
            step_results=step_results,
            trace=trace,
        )