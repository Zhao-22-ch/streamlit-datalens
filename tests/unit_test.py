r"""单元测试：数据读取（含中文编码）、日期列识别、清洗、聚合。

用法：
    set PYTHONPATH=..\..\.lab4env;%PYTHONPATH%
    python tests\unit_test.py
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app  # noqa: E402  （导入时会执行 set_page_config，在无头模式下只产生警告）


class FakeUpload:
    """模拟 st.file_uploader 返回的文件对象。"""

    def __init__(self, name: str, data: bytes) -> None:
        self.name = name
        self._data = data

    def getvalue(self) -> bytes:
        return self._data


CSV_TEXT = "城市,销量,日期\n北京,120,2025-01-01\n上海,98,2025-01-02\n广州,143,2025-01-03\n"

failures: list[str] = []


def expect(label: str, cond: bool, extra: str = "") -> None:
    if cond:
        print(f"[ OK ] {label}")
    else:
        failures.append(label)
        print(f"[FAIL] {label} {extra}")


def test_read_utf8() -> None:
    df = app.read_uploaded_file(FakeUpload("a.csv", CSV_TEXT.encode("utf-8")))
    expect("读取 UTF-8 CSV", len(df) == 3 and list(df.columns) == ["城市", "销量", "日期"], str(df.shape))


def test_read_gbk() -> None:
    df = app.read_uploaded_file(FakeUpload("b.csv", CSV_TEXT.encode("gbk")))
    expect("读取 GBK CSV（不借助外部编码参数）", len(df) == 3 and df.loc[0, "城市"] == "北京")


def test_read_bom() -> None:
    df = app.read_uploaded_file(FakeUpload("c.csv", CSV_TEXT.encode("utf-8-sig")))
    expect("读取带 BOM 的 CSV 且列名无隐藏字符", df.columns[0] == "城市", repr(df.columns[0]))


def test_read_excel() -> None:
    buf = io.BytesIO()
    pd.DataFrame({"a": [1, 2], "b": ["x", "y"]}).to_excel(buf, index=False)
    df = app.read_uploaded_file(FakeUpload("d.xlsx", buf.getvalue()))
    expect("读取 xlsx", df.shape == (2, 2))


def test_datetime_detect() -> None:
    df = pd.DataFrame(
        {
            "编号": ["20240001", "20240002", "20240003", "20240004", "20240005"],
            "下单时间": ["2025-01-01", "2025-01-02", "2025-01-03", "2025-01-04", "2025-01-05"],
            "数量": [1, 2, 3, 4, 5],
        }
    )
    found = app.detect_datetime_columns(df)
    expect("只把真正的日期文本识别为日期列", found == ["下单时间"], str(found))


def test_clean() -> None:
    df = pd.DataFrame(
        {
            "x": [1.0, np.nan, 1.0, np.nan],
            "y": ["a", "b", "a", None],
        }
    )
    before = len(df)
    out, logs = app.clean_dataframe(df, drop_empty=True, drop_dups=True, fill_numeric=True)
    expect("删除全空行 + 去重", len(out) == 2, f"{before} -> {len(out)}")
    expect("数值列缺失值填中位数", not out["x"].isna().any())
    expect("留有操作记录", len(logs) >= 1, str(logs))


def test_aggregate() -> None:
    df = pd.DataFrame({"k": ["a", "a", "b"], "v": [1.0, 3.0, 5.0]})
    total = app.build_aggregate(df, "k", "v", "求和")
    expect("求和聚合", total.loc[total["k"] == "a", "v"].iloc[0] == 4.0)
    avg = app.build_aggregate(df, "k", "v", "平均")
    expect("平均聚合", avg.loc[avg["k"] == "a", "v"].iloc[0] == 2.0)
    cnt = app.build_aggregate(df, "k", "v", "计数")
    expect("计数聚合", cnt.loc[cnt["k"] == "a", "v"].iloc[0] == 2)


def test_demo_data() -> None:
    for name, maker in app.DEMO_SOURCES.items():
        df = maker()
        expect(f"示例数据可生成：{name}", len(df) > 0 and df.shape[1] >= 4, str(df.shape))


def main() -> int:
    for fn in [
        test_read_utf8,
        test_read_gbk,
        test_read_bom,
        test_read_excel,
        test_datetime_detect,
        test_clean,
        test_aggregate,
        test_demo_data,
    ]:
        fn()
    print()
    if failures:
        print(f"共 {len(failures)} 项失败：{failures}")
        return 1
    print("全部通过 ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())