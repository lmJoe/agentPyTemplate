from app.advanced_retrieval.schemas import HybridSearchResult

# # 类负责把检索结果转换成 RAG 提示词中可用的“参考资料上下文”
# 输出包含两部分：
# - context：传给大模型的格式化文本，包含内容、来源、标题、得分和命中方式。
# - sources：结构化来源列表，可用于前端展示引用、生成参考资料链接或进行结果溯源。

# 构建后的上下文大致为：
# 资料 1：
# 来源：docs/refund-policy.md
# 标题：退款规则
# 匹配方式：vector,keyword
# 分数：0.8231
# 内容：未发货订单可在订单详情页申请退款……

# 资料 2：
# 来源：docs/refund-time.md
# 标题：退款到账时间
# 匹配方式：vector
# 分数：0.7442
# 内容：退款审核通过后，通常会在 1 至 7 个工作日到账……


class RAGContextBuilder:
    """
    RAG 上下文构建器。

    将检索结果整理成可直接传给大模型的上下文文本，
    同时提取每段内容对应的来源信息，便于答案引用和溯源。
    """

    def build_context(
        self,
        results: list[HybridSearchResult],
        max_chars: int = 2000,
    ) -> tuple[str, list[dict]]:
        """
        根据检索结果构建上下文和来源列表。

        Args:
            results: 已排序的检索结果。
            max_chars: 上下文允许的最大字符数。

        Returns:
            tuple[str, list[dict]]:
            - context: 拼接后的 RAG 上下文文本；
            - sources: 每段上下文对应的来源信息。
        """
        # 保存最终拼接到 Prompt 中的资料文本。
        context_parts: list[str] = []

        # 保存结构化来源信息，便于前端展示引用或模型生成参考资料。
        sources: list[dict] = []

        # 已使用的上下文字符数。
        used_chars = 0

        # 按检索结果顺序逐条处理，编号从 1 开始。
        for index, item in enumerate(results, start=1):
            # 提取当前文本块的来源与定位信息。
            source = {
                "chunk_id": item.chunk_id,
                "document_id": item.document_id,

                # 优先读取 document_title；没有时回退到 title。
                "document_title": (
                    item.metadata.get("document_title")
                    or item.metadata.get("title")
                ),

                # 文件路径、页码、章节标题等信息。
                "source_path": item.metadata.get("source_path"),
                "page_number": item.metadata.get("page_number"),
                "page_numbers": item.metadata.get("page_numbers"),
                "heading": item.metadata.get("heading"),

                # 最终检索分数和命中来源。
                "score": item.final_score,
                "matched_by": item.matched_by,
            }

            # 清除文本块首尾多余空白。
            content = item.content.strip()

            # 构造一段格式化资料，供大模型理解来源、标题和正文内容。
            part = (
                f"资料 {index}：\n"
                f"来源：{source.get('source_path')}\n"
                f"标题：{source.get('heading') or source.get('document_title')}\n"
                f"匹配方式：{','.join(item.matched_by)}\n"
                f"分数：{item.final_score:.4f}\n"
                f"内容：{content}"
            )

            # 如果加入当前资料会超过上下文长度限制，则停止继续添加。
            if used_chars + len(part) > max_chars:
                break

            # 保存当前资料及其结构化来源信息。
            context_parts.append(part)
            sources.append(source)

            # 更新已使用字符数。
            used_chars += len(part)

        # 用两个换行分隔不同资料块，提高大模型阅读时的结构清晰度。
        context = "\n\n".join(context_parts)

        return context, sources