from app.document_parsing.service import document_parsing_service


def main():
    """批量解析示例目录，并打印汇总信息和各文件的解析结果。"""

    # 递归解析 data/sample_docs 目录中的受支持文件。
    result = document_parsing_service.parse_directory(
        "data/sample_docs",
        tenant_id="tenant_001",
        created_by="u_10001",
    )

    # 打印目录解析的汇总统计。
    print("total:", result.total)      # 扫描到的受支持文件总数
    print("success:", result.success)  # 成功或部分成功的文件数
    print("failed:", result.failed)    # 其他解析状态的文件数

    print("=" * 80)

    # 逐个打印文件的解析结果摘要。
    for document in result.documents:
        print("file:", document.file_name)
        print("status:", document.status)
        print("title:", document.title)
        print("elements:", len(document.elements))  # 解析出的元素数量
        print("errors:", document.errors)            # 解析错误或提示
        print("-" * 80)


# 只有直接运行此脚本时才执行 main()；
# 被其他模块导入时不会自动开始批量解析。
if __name__ == "__main__":
    main()