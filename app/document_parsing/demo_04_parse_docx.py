from pathlib import Path

from docx import Document

from app.document_parsing.service import document_parsing_service


def create_sample_docx():
    """创建一个包含标题、段落和表格的示例 DOCX 文件。"""

    # 设置示例文件的保存路径。
    output_path = Path("data/sample_docs/contract_template.docx")

    # 如果目标目录不存在，则递归创建。
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # 创建一个新的 Word 文档。
    doc = Document()

    # 添加一级标题。
    doc.add_heading(
        "合同模板",
        level=1,
    )

    # 添加普通段落。
    doc.add_paragraph(
        "本合同模板用于企业采购场景。"
    )

    # 添加二级标题和付款条款说明。
    doc.add_heading(
        "付款条款",
        level=2,
    )
    doc.add_paragraph(
        "甲方应在收到发票后 30 个自然日内完成付款。"
    )

    # 创建一个 2 行 3 列的表格，并填写表头和示例数据。
    table = doc.add_table(
        rows=2,
        cols=3,
    )

    table.cell(0, 0).text = "条款"
    table.cell(0, 1).text = "说明"
    table.cell(0, 2).text = "备注"

    table.cell(1, 0).text = "付款周期"
    table.cell(1, 1).text = "30 个自然日"
    table.cell(1, 2).text = "以合同约定为准"

    # 将文档保存到指定路径。
    doc.save(output_path)

    # 返回文件路径，供后续解析使用。
    return output_path


def main():
    """创建示例文档，调用解析服务并打印解析结果。"""

    # 先生成示例 DOCX 文件。
    file_path = create_sample_docx()

    # 调用文档解析服务，并传入租户和创建者信息。
    result = document_parsing_service.parse_file(
        file_path,
        tenant_id="tenant_001",
        created_by="u_10001",
    )

    # 打印解析状态和文档标题。
    print("status:", result.status)
    print("title:", result.title)

    # 打印解析出的元素类型、元数据和内容。
    print("=" * 80)
    print("elements:")
    for element in result.elements:
        print(
            element.type,
            element.metadata,
            "=>",
            element.content,
        )

    # 打印合并后的全文。
    print("=" * 80)
    print("text:")
    print(result.text)


# 只有直接运行此脚本时才执行 main()；
# 被其他模块导入时不会自动创建文件或打印结果。
if __name__ == "__main__":
    main()