from app.document_chunking.schemas import ChunkStrategy
from app.vector_knowledge.schemas import VectorSearchRequest
from app.vector_knowledge.service import VectorKnowledgeService


# 示例就是完整入库和检索链路
# 文档解析
# Chunk 切分
# Embedding
# 写入向量库
# 用户问题向量化
# 相似度搜索
# 返回 TopK
# 返回 score 和 metadata


def main():
    """索引示例文件，并逐条查询知识库。"""
    service = VectorKnowledgeService()

    # 待解析、切分并加入向量索引的文件
    files = [
        "data/sample_docs/after_sales.txt",
        "data/sample_docs/employee_handbook.md",
        "data/sample_docs/help_center.html",
    ]

    # 逐个处理文件：解析文件、按标题切分、生成向量并写入存储
    for file_path in files:
        result = service.index_file(
            file_path=file_path,
            tenant_id="tenant_001",  # 标记文档所属租户
            created_by="u_10001",  # 记录上传或创建文档的用户
            chunk_strategy=ChunkStrategy.HEADING,  # 按标题组织分块
            chunk_size=180,  # 每个分块的目标长度
            chunk_overlap=30,  # 相邻分块之间保留的重叠长度
        )

        print("indexed:", file_path)
        print(result)  # 打印该文件对应的索引构建统计
        print("-" * 80)

    print("vector count:", service.count())  # 显示当前索引中的分块数量
    print("=" * 120)

    # 用不同问题验证索引中的内容能否被检索到
    questions = [
        "订单还没发货，可以退款吗？",
        "年假制度是什么？",
        "帮助中心可以查什么问题？",
        "企业发票需要什么？",
    ]

    for question in questions:
        response = service.search(
            VectorSearchRequest(
                query=question,
                top_k=3,  # 每个问题最多返回 3 条结果
                metadata_filter={
                    "tenant_id": "tenant_001",  # 仅检索该租户的文档分块
                },
            )
        )

        print("question:", question)
        for item in response.results:
            print("score:", round(item.score, 4))  # 相似度分数保留 4 位小数
            print("content:", item.content)
            print("source:", item.metadata.get("source_path"))  # 结果来源文件
            print("heading:", item.metadata.get("heading"))  # 分块关联的标题
            print("-" * 80)

        print("=" * 120)


# 直接运行此文件时才执行演示入口
if __name__ == "__main__":
    main()