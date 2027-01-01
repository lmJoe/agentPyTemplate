from pathlib import Path


SALES_SAMPLE_CSV = """date,month,channel,product,revenue,orders,visitors,ad_spend,refunds,satisfaction
2026-05-01,2026-05,自然流量,AI课程A,12000,80,1600,1000,3,4.7
2026-05-02,2026-05,自然流量,AI课程B,8200,52,1200,800,2,4.6
2026-05-03,2026-05,短视频投放,AI课程A,18800,110,2500,5200,5,4.5
2026-05-04,2026-05,社群转化,AI课程C,9600,60,900,600,1,4.8
2026-06-01,2026-06,自然流量,AI课程A,10500,72,1700,1200,4,4.5
2026-06-02,2026-06,自然流量,AI课程B,7600,50,1300,900,3,4.4
2026-06-03,2026-06,短视频投放,AI课程A,14200,86,2600,5600,8,4.1
2026-06-04,2026-06,社群转化,AI课程C,10200,65,920,700,1,4.7
2026-07-01,2026-07,自然流量,AI课程A,9800,68,1750,1300,4,4.4
2026-07-02,2026-07,自然流量,AI课程B,6900,44,1350,950,4,4.2
2026-07-03,2026-07,短视频投放,AI课程A,9800,63,2750,6000,12,3.8
2026-07-04,2026-07,社群转化,AI课程C,11600,72,950,700,2,4.8
"""


def ensure_sample_csv(
    file_path: str = "data/data_analysis/sales_sample.csv",
) -> str:
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if not path.exists():
        path.write_text(
            SALES_SAMPLE_CSV,
            encoding="utf-8",
        )

    return str(path)