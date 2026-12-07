from pathlib import Path

import fitz

from app.document_parsing.service import document_parsing_service


def create_sample_pdf():
    """创建一个包含退款政策文本的示例 PDF 文件。"""

    # 设置示例 PDF 的保存路径。
    output_path = Path("data/sample_docs/refund_policy.pdf")

    # 如果目标目录不存在，则递归创建。
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # 创建一个新的空 PDF 文档。
    doc = fitz.open()

    # 新建一页，并在指定坐标处添加标题和正文。
    page = doc.new_page()
    page.insert_text(
        (72, 72),                 # 文本起始坐标，单位为 PDF 点
        "Refund Policy",
        fontsize=18,              # 标题字号
    )
    page.insert_text(
        (72, 120),
        "Orders that have not been shipped can be cancelled and refunded.",
        fontsize=12,
    )
    page.insert_text(
        (72, 150),
        "Refunds are usually returned within 1 to 3 business days after approval.",
        fontsize=12,
    )

    # 保存 PDF 文件并关闭文档，释放资源。
    doc.save(output_path)
    doc.close()

    # 返回生成文件的路径，供解析服务使用。
    return output_path


def main():
    """创建示例 PDF，调用解析服务并打印解析结果。"""

    # 生成示例 PDF 文件。
    file_path = create_sample_pdf()

    # 调用文档解析服务，并传入租户和创建者信息。
    result = document_parsing_service.parse_file(
        file_path,
        tenant_id="tenant_001",
        created_by="u_10001",
    )

    # 打印解析状态、文档标题和文件元数据。
    print("status:", result.status)
    print("title:", result.title)
    print("metadata:", result.metadata)

    # 打印每个解析元素的类型、页码和内容。
    print("=" * 80)
    print("elements:")
    for element in result.elements:
        print(
            element.type,
            "page:",
            element.page_number,
            "=>",
            element.content,
        )

    # 打印解析过程中记录的错误或提示。
    print("=" * 80)
    print("errors:")
    print(result.errors)


# 只有直接运行此脚本时才执行 main()；
# 被其他模块导入时不会自动创建文件或打印结果。
if __name__ == "__main__":
    main()