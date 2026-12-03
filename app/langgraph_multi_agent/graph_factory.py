
# 代码提供了一个统一的工作流创建入口：
# - graph_type="data_analysis" 时，创建数据分析工作流。
# - 其他值（包括默认的 "ecommerce"）会创建电商工作流。


# 导入电商多 Agent 工作流的构建函数，并为它起一个更明确的别名。
from app.langgraph_multi_agent.demo_07_ecommerce_multi_agent import (
    build_graph as build_ecommerce_multi_agent_graph,
)

# 导入数据分析多 Agent 工作流的构建函数，并起别名以避免名称冲突。
from app.langgraph_multi_agent.demo_08_data_analysis_multi_agent import (
    build_graph as build_data_analysis_multi_agent_graph,
)


def create_multi_agent_graph(
    graph_type: str = "ecommerce",
):
    """根据类型创建并返回对应的多 Agent 工作流。"""

    # 请求数据分析工作流时，调用对应模块的构建函数。
    if graph_type == "data_analysis":
        return build_data_analysis_multi_agent_graph()

    # 默认创建电商工作流。
    # 未识别的 graph_type 目前也会回退到电商工作流。
    return build_ecommerce_multi_agent_graph()