"""
LangGraph Multi-Agent 协作模式参考代码。

说明：
1. 这个文件用于课程展示。
2. 真正运行需要安装 langgraph、langgraph-supervisor、
   langgraph-swarm、langchain-openai。
3. 教学版代码不依赖真实 LLM，保证下载后可直接运行。
"""


def supervisor_example() -> str:
    """返回主管模式的参考代码字符串。"""

    # r'''...''' 是原始字符串。
    # 下面的内容作为文本返回，不会在调用本函数时执行。
    return r'''
# 导入 OpenAI 聊天模型
from langchain_openai import ChatOpenAI

# 导入用于创建工具调用 Agent 的函数
from langgraph.prebuilt import create_react_agent

# 导入主管模式的构建函数
from langgraph_supervisor import create_supervisor

# 创建模型实例
model = ChatOpenAI(model="gpt-4.1")

# 创建研究 Agent，配置搜索工具和角色提示词
research_agent = create_react_agent(
    model=model,
    tools=[search_web],
    name="research_agent",
    prompt="你是 Research Agent，只负责资料整理。",
)

# 创建写作 Agent，不配置工具
writer_agent = create_react_agent(
    model=model,
    tools=[],
    name="writer_agent",
    prompt="你是 Writer Agent，只负责写报告。",
)

# 创建主管工作流，让 Supervisor 调度两个 Worker
workflow = create_supervisor(
    agents=[research_agent, writer_agent],
    model=model,
    prompt="你是 Supervisor，负责调度 Worker 并输出最终答案。",
)

# 编译工作流
app = workflow.compile()
'''


def handoff_example() -> str:
    """返回任务交接模式的参考代码字符串。"""

    return r'''
# Command 用于返回状态更新和下一步的跳转目标
from langgraph.types import Command

def customer_agent(state) -> Command:
    # 读取最后一条消息的内容，判断是否包含“退款”
    if "退款" in state["messages"][-1].content:
        # 更新当前活动 Agent，并跳转到退款 Agent 节点
        return Command(
            update={"active_agent": "refund_agent"},
            goto="refund_agent",
        )

    # 没有匹配到退款关键词时，写入答复并结束流程
    return Command(
        update={"answer": "客服 Agent 已处理。"},
        goto="__end__",
    )
'''


def swarm_example() -> str:
    """返回 Swarm 模式的参考代码字符串。"""

    return r'''
# 导入创建 Swarm 和交接工具的函数
from langgraph_swarm import create_swarm, create_handoff_tool

# Swarm 中每个 Agent 可以根据专长 handoff 给其他 Agent。
# 适合多领域动态对话，但企业落地要特别注意权限、Trace 和循环控制。
'''