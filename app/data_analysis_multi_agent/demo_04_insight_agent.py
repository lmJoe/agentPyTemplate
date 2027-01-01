from app.data_analysis_multi_agent.agents import (
    DataAgent,
    InsightAgent,
    MetricAgent,
)

# 演示 InsightAgent 如何生成业务洞察：先加载示例销售数据，再计算指标，最后根据指标生成洞察并逐条打印。


def main():
    """加载示例数据、计算指标，并生成业务洞察。"""

    # 创建数据智能体，读取内置示例数据，
    # 再从输出中取出销售记录列表
    records = DataAgent().run(
        csv_text=None,
        use_sample_data=True,
    ).output["records"]

    # 创建指标智能体，计算销售记录的汇总指标
    metrics = MetricAgent().run(records).output

    # 创建洞察智能体，根据指标生成业务洞察
    result = InsightAgent().run(metrics)

    # 打印洞察生成步骤的状态和摘要
    print("status:", result.status)
    print("summary:", result.summary)

    # 逐条打印业务洞察
    # 每条洞察包含标题、发现、依据、建议和严重程度
    for insight in result.output:
        print(insight)


# 直接运行此文件时执行 main()；
# 被其他模块导入时不会自动执行。
if __name__ == "__main__":
    main()