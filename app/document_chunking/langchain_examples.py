def demo_recursive_character_splitter():
    """演示按分隔符优先级递归切分普通文本。"""

    # 在函数内导入依赖，只有运行此演示时才需要该库。
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    text = (
        "订单未发货时，用户可以申请取消订单并退款。\n\n"
        "订单已发货后，用户需要收到商品后再申请退货退款。\n\n"
        "如果商品存在质量问题，用户可以提交照片或视频凭证申请售后。"
    )

    # 设置切片长度、重叠长度和分隔符优先级。
    # 切分器会优先尝试按段落、换行、句号、逗号切分，
    # 最后才会逐字符切分。
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=50,
        chunk_overlap=10,
        separators=[
            "\n\n",
            "\n",
            "。",
            "，",
            "",
        ],
    )

    # 将示例文本拆分成多个文本块。
    chunks = splitter.split_text(text)

    # 按顺序打印每个切片。
    for index, chunk in enumerate(chunks):
        print("chunk", index)
        print(chunk)
        print("-" * 80)


def demo_markdown_header_splitter():
    """演示根据 Markdown 标题切分文档。"""

    from langchain_text_splitters import MarkdownHeaderTextSplitter

    # 示例 Markdown 文本，包含不同层级的标题和正文。
    markdown_text = """\
# 员工手册

## 考勤制度

员工需要按照公司规定时间打卡。

## 年假制度

员工入职满一年后，可以申请年假。
申请年假需要提前提交审批。

## 报销制度

差旅报销需要提交发票、行程单和审批记录。
"""

    # 指定要识别的标题标记，以及对应的元数据字段名。
    headers_to_split_on = [
        ("#", "一级标题"),
        ("##", "二级标题"),
        ("###", "三级标题"),
    ]

    splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=headers_to_split_on,
    )

    # 按标题结构拆分 Markdown，结果中会包含标题层级元数据。
    docs = splitter.split_text(markdown_text)

    # 打印每个结果块的正文和标题元数据。
    for index, doc in enumerate(docs):
        print("doc", index)
        print("content:", doc.page_content)
        print("metadata:", doc.metadata)
        print("-" * 80)


def demo_python_code_splitter():
    """演示使用 Python 语言规则切分代码。"""

    from langchain_text_splitters import (
        Language,
        RecursiveCharacterTextSplitter,
    )

    # 示例代码，包含两个方法。
    code = '''\
class OrderService:
    def query_order(self, order_id: str):
        return {"order_id": order_id}

    def refund_order(self, order_id: str):
        return {"success": True}
'''

    # 根据 Python 代码结构选择递归切分规则。
    splitter = RecursiveCharacterTextSplitter.from_language(
        language=Language.PYTHON,
        chunk_size=80,
        chunk_overlap=0,
    )

    # 创建文档对象列表，每个对象包含一个代码切片。
    docs = splitter.create_documents([code])

    # 按顺序打印各个代码切片。
    for index, doc in enumerate(docs):
        print("doc", index)
        print(doc.page_content)
        print("-" * 80)






# **这段代码用三个示例演示 LangChain 的文本切分器：
# - RecursiveCharacterTextSplitter：按指定分隔符顺序切分普通文本，并控制切片长度和重叠。
# - MarkdownHeaderTextSplitter：依据 Markdown 标题切分内容，并将标题层级保存在元数据中。
# - RecursiveCharacterTextSplitter.from_language()：使用 Python 语言对应的分隔规则切分代码。


def main():
    """依次运行三种切分方式的演示。"""

    print("RecursiveCharacterTextSplitter:")
    demo_recursive_character_splitter()

    print("=" * 120)
    print("MarkdownHeaderTextSplitter:")
    demo_markdown_header_splitter()

    print("=" * 120)
    print("PythonCodeTextSplitter:")
    demo_python_code_splitter()


# 只有直接运行此脚本时才执行 main()。
if __name__ == "__main__":
    main()