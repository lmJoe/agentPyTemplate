"""
真实 LangGraph 版本参考。

说明：
1. 本文件用于课程展示。
2. 真正运行需要安装 langgraph、langchain-openai。
3. 教学版主流程不依赖真实 LLM，方便学员下载后直接跑。
"""


def langgraph_data_analysis_example() -> str:
    return r'''
from typing import TypedDict, Annotated
from operator import add

from langgraph.graph import StateGraph, START, END


class DataAnalysisState(TypedDict):
    user_goal: str
    csv_text: str | None
    records: list
    metrics: dict
    insights: list
    charts: list
    report_markdown: str
    review: dict
    trace: Annotated[list[str], add]


def data_node(state: DataAnalysisState):
    # Data Agent: 读取数据
    return {
        "records": [],
        "trace": ["Data Agent 完成数据读取。"],
    }


def metric_node(state: DataAnalysisState):
    # Metric Agent: 计算指标
    return {
        "metrics": {},
        "trace": ["Metric Agent 完成指标计算。"],
    }


def insight_node(state: DataAnalysisState):
    # Insight Agent: 生成洞察
    return {
        "insights": [],
        "trace": ["Insight Agent 完成洞察分析。"],
    }


def chart_node(state: DataAnalysisState):
    # Chart Agent: 生成图表配置
    return {
        "charts": [],
        "trace": ["Chart Agent 完成图表配置。"],
    }


def writer_node(state: DataAnalysisState):
    # Writer Agent: 生成报告
    return {
        "report_markdown": "# 分析报告",
        "trace": ["Writer Agent 完成报告写作。"],
    }


def reviewer_node(state: DataAnalysisState):
    # Reviewer Agent: 审查报告
    return {
        "review": {"score": 90, "passed": True},
        "trace": ["Reviewer Agent 完成审查。"],
    }


workflow = StateGraph(DataAnalysisState)

workflow.add_node("data", data_node)
workflow.add_node("metric", metric_node)
workflow.add_node("insight", insight_node)
workflow.add_node("chart", chart_node)
workflow.add_node("writer", writer_node)
workflow.add_node("reviewer", reviewer_node)

workflow.add_edge(START, "data")
workflow.add_edge("data", "metric")
workflow.add_edge("metric", "insight")
workflow.add_edge("insight", "chart")
workflow.add_edge("chart", "writer")
workflow.add_edge("writer", "reviewer")
workflow.add_edge("reviewer", END)

app = workflow.compile()
'''