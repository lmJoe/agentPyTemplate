from app.data_analysis_multi_agent.agents import (
    DataAgent,
    MetricAgent,
)

# 演示 DataAgent 和 MetricAgent 的配合：先加载示例销售数据，再根据销售记录计算业务指标。


def main():
    """加载示例数据，并计算销售指标。"""

    # 创建数据智能体并运行：
    # 未提供 CSV 文本，因此使用内置示例数据
    data_result = DataAgent().run(
        csv_text=None,
        use_sample_data=True,
    )

    # 从数据智能体的输出中取出销售记录列表
    records = data_result.output["records"]

    # 创建指标智能体，根据销售记录计算汇总指标
    metric_result = MetricAgent().run(records)

    # 打印指标计算的状态和摘要
    print("status:", metric_result.status)
    print("summary:", metric_result.summary)

    # 打印指标汇总，包含总收入、订单数、转化率等
    print(metric_result.output)


# 直接运行此文件时执行 main()；
# 被其他模块导入时不会自动执行。
if __name__ == "__main__":
    main()