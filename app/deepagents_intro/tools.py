from app.deepagents_intro.schemas import ToolResult
# 导入统一的工具调用结果模型

# 实现教学工具

class MockResearchTool:
    """
    模拟搜索工具。

    根据查询内容中的关键词返回预设搜索结果，
    用于演示 Agent 如何调用外部研究或搜索工具。
    """

    def search(
        self,
        query: str,
    ) -> ToolResult:
        """
        模拟执行搜索。

        参数：
        - query：用户或智能体传入的搜索关键词。

        返回：
        - ToolResult：包含工具名称、输入内容和模拟搜索结果。
        """

        # 查询中包含“AI Agent 平台”或“竞品”时，
        # 返回预设的 Agent 平台竞品信息。
        if "AI Agent 平台" in query or "竞品" in query:
            output = (
                "模拟搜索结果：\n"
                "1. Dify：偏应用编排和企业知识库。\n"
                "2. Coze：偏低门槛 Bot 和工作流搭建。\n"
                "3. LangGraph：偏开发者 Agent 编排框架。\n"
                "4. AutoGen：偏多 Agent 协作研究。\n"
                "5. CrewAI：偏角色化 Agent 团队协作。"
            )

        # 查询中包含 RAG 时，返回企业知识库的典型组成部分。
        elif "RAG" in query:
            output = (
                "模拟搜索结果：RAG 企业知识库通常包含文档解析、"
                "Chunk、Embedding、Vector Store、Retrieval、Evaluation。"
            )

        # 其他查询统一返回通用模拟结果。
        else:
            output = (
                f"模拟搜索结果：找到与「{query}」相关的资料，"
                "但需要进一步整理。"
            )

        # 返回统一格式的工具执行结果
        return ToolResult(
            tool_name="mock_search",
            input=query,
            output=output,
        )


class MockAnalysisTool:
    """
    模拟分析工具。

    用于演示 Agent 在获得搜索资料后，
    如何调用分析工具生成结论。
    """

    def analyze(
        self,
        content: str,
    ) -> ToolResult:
        """
        模拟分析文本内容。

        参数：
        - content：需要分析的文本内容。

        返回：
        - ToolResult：包含工具名称、原始输入和模拟分析结论。
        """

        # 当前教学版本直接返回固定结论，
        # 没有真正根据 content 的具体内容进行推理。
        output = (
            "分析结论：\n"
            "1. 低门槛平台更适合业务人员快速搭建。\n"
            "2. 开发者框架更适合复杂企业系统集成。\n"
            "3. 企业级 Agent 平台通常需要 RAG、工具调用、权限、日志、评估和部署能力。\n"
            "4. 趋势是从单点 Chatbot 走向可编排、可观测、可评估的 Agent 平台。"
        )

        return ToolResult(
            tool_name="mock_analyze",
            input=content,
            output=output,
        )