from app.data_analysis_multi_agent.service import (
    data_analysis_multi_agent_service,
)

# 演示如何运行完整分析流程，并查看报告的审核结果。它使用示例销售数据，启用审核后打印评分、是否通过、发现的问题和改进建议。


def main():
    """使用示例数据生成报告，并查看报告的审核结果。"""

    # 通过服务层启动完整分析流程
    result = data_analysis_multi_agent_service.run(
        # 设置分析目标
        user_goal="帮我生成销售数据分析报告，并检查报告质量。",

        # 未提供 CSV 文本，使用内置示例数据
        use_sample_data=True,

        # 启用 ReviewerAgent 审核步骤
        enable_review=True,
    )

    # 打印审核结果，通常包含 score、passed、issues 和 suggestions
    print(result["review"])


# 直接运行此文件时执行 main()；
# 被其他模块导入时不会自动执行。
if __name__ == "__main__":
    main()