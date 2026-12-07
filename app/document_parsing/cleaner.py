import re

# clean_text() 统一换行符，压缩多余空格和空行，并清理每行及全文首尾的空白。
# remove_repeated_lines() 统计非空行的出现次数，并删除重复次数达到 min_repeat 的行。默认出现 3 次及以上就会被删除，常用于简单识别重复页眉或页脚。
# 基础清洗：
# 统一换行
# 压缩空白
# 去掉多余空行
# 必要时去掉重复页眉页脚

class TextCleaner:
    """用于清理文档文本的工具类。"""

    def clean_text(
        self,
        text: str,
    ) -> str:
        """规范换行符、空格和空行，并去掉文本首尾空白。"""

        # 空字符串或其他空值直接返回空字符串。
        if not text:
            return ""

        # 将 Windows 和旧版 Mac 的换行符统一为换行符 \n。
        text = text.replace("\r\n", "\n")
        text = text.replace("\r", "\n")

        # 将连续的空格或制表符压缩为一个普通空格。
        text = re.sub(r"[ \t]+", " ", text)

        # 将连续 3 个及以上的换行压缩为两个，保留段落间距。
        text = re.sub(r"\n{3,}", "\n\n", text)

        # 去掉每一行开头和结尾的空白字符。
        lines = [
            line.strip()
            for line in text.split("\n")
        ]

        # 用统一的换行符重新连接各行。
        text = "\n".join(lines)

        # 去掉整个文本开头和结尾的空白字符。
        return text.strip()

    def remove_repeated_lines(
        self,
        text: str,
        min_repeat: int = 3,
    ) -> str:
        """尝试移除重复出现的行，例如文档中的页眉或页脚。

        如果一行出现次数达到 min_repeat 次，就会从结果中删除。
        这是简单的规则：正文中重复出现的行也可能被删除，
        因此用于生产环境时应谨慎。
        """

        # 去除每行首尾空白，并忽略空行。
        lines = [
            line.strip()
            for line in text.split("\n")
            if line.strip()
        ]

        # 统计每一行在文档中的出现次数。
        counter: dict[str, int] = {}

        for line in lines:
            counter[line] = counter.get(line, 0) + 1

        # 保留出现次数少于 min_repeat 的行。
        cleaned_lines = [
            line
            for line in lines
            if counter.get(line, 0) < min_repeat
        ]

        # 用换行符连接处理后的各行。
        return "\n".join(cleaned_lines)