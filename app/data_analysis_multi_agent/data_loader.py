import csv
from io import StringIO
from pathlib import Path

# 导入示例 CSV 内容和创建示例 CSV 文件的函数
from app.data_analysis_multi_agent.sample_data import (
    SALES_SAMPLE_CSV,
    ensure_sample_csv,
)

# 导入销售记录和数据质量报告的数据结构
from app.data_analysis_multi_agent.schemas import (
    DataQualityReport,
    SalesRecord,
)

# 代码定义了 SalesDataLoader，用于从 CSV 文本、示例数据或本地文件中加载销售数据，并将每一行转换成上一段代码中的 SalesRecord 对象。
# 同时，它会返回一份 DataQualityReport，说明是否缺少字段、哪些行解析失败等


# CSV 文件必须包含的表头字段
REQUIRED_FIELDS = [
    "date",          # 日期
    "month",         # 月份
    "channel",       # 销售渠道
    "product",       # 产品
    "revenue",       # 销售收入
    "orders",        # 订单数
    "visitors",      # 访问人数
    "ad_spend",      # 广告支出
    "refunds",       # 退款订单数
    "satisfaction",  # 满意度
]


class SalesDataLoader:
    """加载销售数据，并对 CSV 表头和数据行进行基本检查。"""

    def load_from_text(
        self,
        csv_text: str,
    ) -> tuple[list[SalesRecord], DataQualityReport]:
        """从 CSV 格式的字符串加载数据。"""

        # StringIO 将字符串包装成类似文件的对象，供 csv.DictReader 读取。
        # DictReader 会以 CSV 的第一行为表头，将后续每一行转换成字典。
        reader = csv.DictReader(
            StringIO(csv_text)
        )

        # 将读取到的数据行和表头交给统一的解析方法处理。
        # 如果没有读取到表头，使用空列表。
        return self._parse_rows(
            rows=list(reader),
            fieldnames=reader.fieldnames or [],
        )

    def load_sample(
        self,
    ) -> tuple[list[SalesRecord], DataQualityReport]:
        """加载项目中预设的示例销售数据。"""

        # 确保示例 CSV 文件存在。
        ensure_sample_csv()

        # 这里实际解析的是导入的 CSV 字符串，而不是读取刚确保存在的文件。
        return self.load_from_text(SALES_SAMPLE_CSV)

    def load_from_file(
        self,
        file_path: str,
    ) -> tuple[list[SalesRecord], DataQualityReport]:
        """从指定路径读取 CSV 文件。"""

        # 使用 UTF-8 编码读取整个文件的文本内容。
        text = Path(file_path).read_text(
            encoding="utf-8"
        )

        # 复用 CSV 文本的加载逻辑。
        return self.load_from_text(text)

    def _parse_rows(
        self,
        rows: list[dict],
        fieldnames: list[str],
    ) -> tuple[list[SalesRecord], DataQualityReport]:
        """检查表头，并将每一行数据转换成 SalesRecord 对象。"""

        # 找出必需字段中没有出现在 CSV 表头里的字段。
        missing_fields = [
            field for field in REQUIRED_FIELDS
            if field not in fieldnames
        ]

        # 保存解析过程中的警告，例如某一行数字格式不正确。
        warnings: list[str] = []

        if missing_fields:
            # 缺少必需表头时，不继续解析数据。
            return [], DataQualityReport(
                row_count=0,
                missing_fields=missing_fields,
                warnings=[
                    "CSV 缺少必要字段，无法继续分析。"
                ],
            )

        # 保存成功解析的销售记录。
        records: list[SalesRecord] = []

        # 从 1 开始给数据行编号；这个编号不包括 CSV 表头。
        for index, row in enumerate(rows, start=1):
            try:
                # 从当前行取出字段，并将数值字段转换为对应类型。
                records.append(
                    SalesRecord(
                        date=row["date"],
                        month=row["month"],
                        channel=row["channel"],
                        product=row["product"],
                        revenue=float(row["revenue"]),
                        orders=int(row["orders"]),
                        visitors=int(row["visitors"]),
                        ad_spend=float(row["ad_spend"]),
                        refunds=int(row["refunds"]),
                        satisfaction=float(row["satisfaction"]),
                    )
                )
            except Exception as exc:
                # 当前行解析失败时记录警告，继续处理后面的行。
                warnings.append(
                    f"第 {index} 行解析失败：{exc}"
                )

        if not records:
            # 没有任何一行成功解析时，补充提示。
            warnings.append(
                "没有解析到有效数据。"
            )

        # 返回成功解析的记录，以及数据质量报告。
        return records, DataQualityReport(
            row_count=len(records),
            missing_fields=[],
            warnings=warnings,
        )