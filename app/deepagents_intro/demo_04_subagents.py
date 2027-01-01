# 从 deep_agent 模块导入三个职责不同的子 Agent
from app.deepagents_intro.deep_agent import (
    AnalysisSubAgent,
    ResearchSubAgent,
    WriterSubAgent,
)

# 代码演示了一个手动串联的多 Agent 工作流

# ResearchSubAgent
#     ↓ 调研资料
# AnalysisSubAgent
#     ↓ 分析结论
# WriterSubAgent
#     ↓
# 最终调研报告

# 三个子 Agent 的职责分别是：
# - ResearchSubAgent：根据关键词搜集 AI Agent 平台竞品资料。
# - AnalysisSubAgent：读取调研资料，分析产品能力、行业趋势等内容。
# - WriterSubAgent：将用户任务、调研资料和分析结论整理为 Markdown 格式报告。

def main():
    # 创建资料调研 Agent，负责搜集竞品信息
    research_agent = ResearchSubAgent()

    # 创建分析 Agent，负责从资料中提炼趋势和结论
    analysis_agent = AnalysisSubAgent()

    # 创建写作 Agent，负责整合资料与分析结果，生成报告
    writer_agent = WriterSubAgent()

    # 第一步：执行竞品资料调研
    # 返回的 research_result 中通常包含 agent_name、task 和 result 等字段
    research_result = research_agent.run(
        "AI Agent 平台 竞品 调研"
    )

    # 第二步：基于调研资料进行分析
    # research_result.result 是调研 Agent 输出的资料内容
    analysis_result = analysis_agent.run(
        task="分析 AI Agent 平台趋势",
        content=research_result.result,
    )

    # 第三步：整合调研资料和分析结论，生成结构化报告
    writer_result = writer_agent.run(
        task="输出 AI Agent 平台竞品调研报告",
        research_notes=research_result.result,
        analysis_notes=analysis_result.result,
    )

    # 输出调研阶段的结果
    print("research:")
    print(research_result.result)

    # 输出分隔线
    print("=" * 80)

    # 输出分析阶段的结果
    print("analysis:")
    print(analysis_result.result)

    # 输出分隔线
    print("=" * 80)

    # 输出最终生成的报告
    print("report:")
    print(writer_result.result)


# 仅在直接运行当前文件时执行 main()
# 若该文件被其他模块导入，则不会自动执行。
if __name__ == "__main__":
    main()