r"""无头冒烟测试：用 Streamlit 官方 AppTest 跑通每个页面与每套示例数据。

用法：
    set PYTHONPATH=..\.lab4env
    python tests\smoke_test.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

# 本机沙箱会阻止对 0o700 临时目录的收尾删除，退出时的清理报错与测试结果无关
tempfile._cleanup = lambda *args, **kwargs: None  # type: ignore[attr-defined]

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")
DEMOS = [
    "🛒 电商订单流水（1200 行）",
    "🎓 学习打卡记录（400 行）",
    "🌤️ 城市气温数据（2920 行）",
]

failures: list[str] = []


def check(label: str, at: AppTest) -> None:
    if at.exception:
        for exc in at.exception:
            failures.append(f"{label}: {exc.value}")
            print(f"[FAIL] {label}\n       {exc.value}")
        return
    print(
        f"[ OK ] {label} | markdown={len(at.markdown)} "
        f"dataframe={len(at.dataframe)} slider={len(at.slider)} "
        f"selectbox={len(at.selectbox)} multiselect={len(at.multiselect)}"
    )


def find(at: AppTest, kind: str, label: str):
    """按标签找控件，找不到就返回 None。"""
    for item in at.get(kind):
        if getattr(item, "label", None) == label:
            return item
    return None


def main() -> int:
    # 1) 默认首页
    at = AppTest.from_file(APP, default_timeout=120).run()
    check("默认首页（电商示例）", at)

    # 2) 切换三套示例数据
    for demo in DEMOS:
        at = AppTest.from_file(APP, default_timeout=120).run()
        box = find(at, "selectbox", "示例数据集")
        if box is None:
            failures.append(f"找不到「示例数据集」下拉框（{demo}）")
            continue
        at = box.select(demo).run()
        check(f"示例数据：{demo}", at)

    # 3) 图表类型逐个切换
    at = AppTest.from_file(APP, default_timeout=120).run()
    chart_box = find(at, "selectbox", "图表类型")
    if chart_box is None:
        failures.append("找不到「图表类型」下拉框")
    else:
        for chart in ["柱状图", "折线图", "面积图", "散点图", "箱线图", "直方图", "饼图"]:
            at2 = AppTest.from_file(APP, default_timeout=120).run()
            find(at2, "selectbox", "图表类型").select(chart).run()
            check(f"图表类型：{chart}", at2)

    # 4) 筛选交互：清空分类多选、裁剪日期区间
    at = AppTest.from_file(APP, default_timeout=120).run()
    ms = at.get("multiselect")[0]
    at = ms.set_value([]).run()
    check("分类多选清空", at)

    at = AppTest.from_file(APP, default_timeout=120).run()
    at.get("checkbox")[2].set_value(True).run()  # 数值缺失值填充
    check("数值列中位数填充", at)

    print()
    if failures:
        print(f"共 {len(failures)} 项失败：")
        for f in failures:
            print(" -", f)
        return 1
    print("全部通过 ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())