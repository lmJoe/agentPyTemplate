from app.data_analysis_multi_agent.agents import (
    ChartAgent,
    DataAgent,
    MetricAgent,
)

# 演示 ChartAgent 如何生成图表配置

def main():
    """加载示例数据、计算指标，并生成图表配置。"""

    # 创建数据智能体，读取内置示例数据，
    # 再从输出中取出销售记录列表
    records = DataAgent().run(
        csv_text=None,
        use_sample_data=True,
    ).output["records"]

    # 创建指标智能体，根据销售记录计算汇总指标
    metrics = MetricAgent().run(records).output

    # 创建图表智能体，根据指标生成图表配置
    result = ChartAgent().run(metrics)

    # 打印图表生成步骤的状态和摘要
    print("status:", result.status)
    print("summary:", result.summary)

    # 逐个打印生成的图表
    for chart in result.output:
        # 打印图表标识，例如 monthly_revenue
        print(chart.chart_id)

        # 打印 ECharts 配置字典
        print(chart.option)

        # 打印分隔线，方便区分不同图表
        print("=" * 100)


# 直接运行此文件时执行 main()；
# 被其他模块导入时不会自动执行。
if __name__ == "__main__":
    main()