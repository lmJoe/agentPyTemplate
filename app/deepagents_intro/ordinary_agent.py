from app.deepagents_intro.tools import MockResearchTool
# 导入模拟搜索工具


# 普通Agent 用于和deepAgent做对比 

class OrdinaryAgent:
    """
    普通 Agent 教学版。

    特点：
    1. 不拆分复杂任务。
    2. 不维护待办事项列表。
    3. 不读写工作区文件。
    4. 不委派子智能体。
    5. 仅根据当前请求直接生成回答。
    """

    def __init__(self):
        # 创建一个模拟搜索工具实例
        self.search_tool = MockResearchTool()

    def run(
        self,
        user_request: str,
    ) -> str:
        """
        接收用户请求并返回回答。

        参数：
        - user_request：用户输入的问题或任务描述。

        返回：
        - 字符串形式的回答。
        """

        # 当请求中包含“调研”或“竞品”时，
        # 调用模拟搜索工具获取相关资料。
        if "调研" in user_request or "竞品" in user_request:
            search_result = self.search_tool.search(user_request)

            # search_result 是 ToolResult 对象；
            # .output 是工具返回的搜索结果文本。
            return (
                "我查到了一些资料：\n"
                f"{search_result.output}\n\n"
                "简单结论：AI Agent 平台正在从简单聊天机器人，"
                "升级到具备工作流、知识库、工具调用和多 Agent 协作能力的平台。"
            )

        # 未命中关键词时，返回固定的普通回答
        return "这是一个普通 Agent 的简单回答。"