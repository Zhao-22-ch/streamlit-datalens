"""
DataLens · 智能数据分析小助手
==============================

实验 4：使用 Streamlit 构建 Web 应用并部署到 Streamlit Community Cloud。

功能概览
--------
1. 数据输入：内置 3 套示例数据，或上传 CSV / Excel 文件
2. 数据清洗：去重、去空行、数值列缺失值填充
3. 交互筛选：分类型多选 + 数值区间筛选
4. 指标看板：行数、列数、缺失率、数值列数等 KPI
5. 可视化：柱状 / 折线 / 散点 / 箱线 / 直方图 / 饼图 / 面积图
6. 相关性分析：数值列皮尔逊相关系数热力图
7. 描述统计与结果导出（CSV 下载）

运行方式
--------
    pip install -r requirements.txt
    streamlit run app.py
"""

from __future__ import annotations

import inspect
import io
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# 页面基础配置
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="DataLens · 数据分析小助手",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

FONT_STACK = "'Microsoft YaHei', 'PingFang SC', 'Noto Sans CJK SC', 'Source Han Sans SC', sans-serif"

CUSTOM_CSS = """
<style>
  /* 全局字体与留白 */
  html, body, [class*="css"] { font-family: 'Microsoft YaHei', 'PingFang SC', sans-serif; }
  .block-container { padding-top: 2.2rem; padding-bottom: 3rem; }

  /* 顶部主视觉卡片 */
  .hero {
    background: linear-gradient(120deg, #4f46e5 0%, #6d28d9 45%, #0ea5e9 100%);
    border-radius: 22px;
    padding: 28px 34px;
    color: #ffffff;
    box-shadow: 0 18px 40px -18px rgba(79, 70, 229, .65);
    margin-bottom: 22px;
  }
  .hero h1 { font-size: 2.0rem; margin: 0 0 8px 0; font-weight: 700; letter-spacing: .5px; }
  .hero p  { margin: 0; font-size: .95rem; opacity: .92; line-height: 1.7; }
  .hero .tag {
    display: inline-block; margin-top: 14px; padding: 4px 12px;
    border-radius: 999px; font-size: .78rem;
    background: rgba(255, 255, 255, .18); border: 1px solid rgba(255, 255, 255, .35);
    margin-right: 8px;
  }

  /* 指标卡片 */
  .kpi {
    background: #ffffff;
    border: 1px solid #ecebf5;
    border-radius: 16px;
    padding: 16px 18px;
    box-shadow: 0 6px 18px -12px rgba(23, 23, 48, .35);
    height: 100%;
  }
  .kpi .label { font-size: .8rem; color: #6b7280; letter-spacing: .3px; }
  .kpi .value { font-size: 1.65rem; font-weight: 700; color: #1f1b4d; line-height: 1.3; }
  .kpi .hint  { font-size: .74rem; color: #9ca3af; }

  /* 小节标题 */
  .section-title {
    font-size: 1.05rem; font-weight: 700; color: #1f1b4d;
    margin: 18px 0 6px 0;
  }

  /* 侧边栏标题 */
  section[data-testid="stSidebar"] h2 { font-size: 1.05rem; }

  /* 表格圆角 */
  div[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; }
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# 版本兼容：Streamlit 新版用 width="stretch"，旧版用 **full_width()
# ---------------------------------------------------------------------------
def _supports(func, param: str) -> bool:
    try:
        return param in inspect.signature(func).parameters
    except (TypeError, ValueError):  # 某些版本拿不到签名
        return False


_FULL_WIDTH_KW = "width" if _supports(st.dataframe, "width") else "use_container_width"


def full_width() -> dict:
    """返回让控件铺满容器宽度的关键字参数。"""
    return {_FULL_WIDTH_KW: "stretch" if _FULL_WIDTH_KW == "width" else True}


# ---------------------------------------------------------------------------
# 示例数据生成
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def make_demo_ecommerce(n: int = 1200, seed: int = 42) -> pd.DataFrame:
    """电商订单流水：日期 × 品类 × 渠道。"""
    rng = np.random.default_rng(seed)
    start = datetime(2024, 1, 1)
    dates = [start + timedelta(days=int(d)) for d in rng.integers(0, 540, n)]

    categories = ["数码家电", "服饰鞋包", "美妆个护", "食品生鲜", "家居日用", "图书文娱"]
    channels = ["App", "小程序", "PC 官网", "直播间"]
    cities = ["北京", "上海", "广州", "深圳", "杭州", "成都", "武汉", "西安"]

    price_map = dict(zip(categories, [880, 210, 160, 65, 130, 45]))
    category = rng.choice(categories, n, p=[.16, .24, .16, .2, .14, .1])
    base_price = np.array([price_map[c] for c in category], dtype=float)
    price = np.round(base_price * rng.normal(1.0, 0.28, n).clip(0.35, 2.4), 2)
    qty = rng.integers(1, 6, n)
    discount = np.round(rng.choice([1.0, 0.95, 0.9, 0.85, 0.8], n, p=[.34, .2, .2, .16, .1]), 2)

    df = pd.DataFrame(
        {
            "订单日期": pd.to_datetime(dates),
            "品类": category,
            "渠道": rng.choice(channels, n, p=[.4, .28, .18, .14]),
            "城市": rng.choice(cities, n),
            "单价": price,
            "数量": qty,
            "折扣": discount,
        }
    )
    df["销售额"] = np.round(df["单价"] * df["数量"] * df["折扣"], 2)
    df["订单编号"] = [f"SO{20240000 + i}" for i in range(1, n + 1)]

    # 人为制造少量缺失值，便于演示数据清洗
    hole = rng.choice(df.index, size=max(3, n // 60), replace=False)
    df.loc[hole, "折扣"] = np.nan
    return df.sort_values("订单日期").reset_index(drop=True)


@st.cache_data(show_spinner=False)
def make_demo_study(n: int = 400, seed: int = 7) -> pd.DataFrame:
    """学习打卡数据：用于演示散点与相关性。"""
    rng = np.random.default_rng(seed)
    hours = np.round(rng.normal(3.4, 1.3, n).clip(0.3, 9.5), 1)
    score = np.round(52 + 7.6 * hours + rng.normal(0, 7, n), 1).clip(20, 100)
    df = pd.DataFrame(
        {
            "学号": [f"2025{i:04d}" for i in range(1, n + 1)],
            "专业": rng.choice(["计算机", "软件工程", "数据科学", "电子信息"], n),
            "打卡日期": pd.to_datetime(
                [datetime(2025, 3, 1) + timedelta(days=int(d)) for d in rng.integers(0, 120, n)]
            ),
            "每日学习时长": hours,
            "刷题数量": rng.integers(0, 40, n),
            "期末成绩": score,
        }
    )
    return df.sort_values("打卡日期").reset_index(drop=True)


@st.cache_data(show_spinner=False)
def make_demo_weather(n: int = 730, seed: int = 2024) -> pd.DataFrame:
    """城市气温数据：用于演示折线 / 面积图。"""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2023-01-01", periods=n, freq="D")
    base = 16 + 11 * np.sin(np.linspace(-np.pi / 2, 3 * np.pi / 2, n))
    cities = ["北京", "上海", "广州", "哈尔滨"]
    rows = []
    for i, c in enumerate(cities):
        offset = [-3.5, 1.2, 5.8, -9.4][i]
        temp = np.round(base + offset + rng.normal(0, 1.6, n), 1)
        rain = np.round(np.abs(rng.normal(0, 6, n)) * (temp > 5), 1)
        rows.append(
            pd.DataFrame({"日期": dates, "城市": c, "平均气温": temp, "降水量": rain})
        )
    return pd.concat(rows, ignore_index=True)


DEMO_SOURCES = {
    "🛒 电商订单流水（1200 行）": make_demo_ecommerce,
    "🎓 学习打卡记录（400 行）": make_demo_study,
    "🌤️ 城市气温数据（2920 行）": make_demo_weather,
}


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------
def read_uploaded_file(uploaded) -> pd.DataFrame:
    """读取上传的 CSV / Excel，CSV 自动尝试多种编码。"""
    name = uploaded.name.lower()
    if name.endswith(".csv"):
        raw = uploaded.getvalue()
        for enc in ("utf-8-sig", "utf-8", "gbk", "gb18030", "latin-1"):
            try:
                return pd.read_csv(io.BytesIO(raw), encoding=enc)
            except (UnicodeDecodeError, pd.errors.ParserError):
                continue
        raise ValueError("无法解析该 CSV 文件的编码，请另存为 UTF-8 后重试。")

    if name.endswith((".xlsx", ".xls")):
        # 统一包一层 BytesIO：既能兼容 st.file_uploader，也能避免指针位置问题
        return pd.read_excel(io.BytesIO(uploaded.getvalue()))

    raise ValueError("目前仅支持 .csv / .xlsx / .xls 格式。")


def is_text_like(s: pd.Series) -> bool:
    """是否为文本类列。兼容 pandas 2 的 object 与 pandas 3 的 str 扩展类型。"""
    return (
        pd.api.types.is_object_dtype(s)
        or pd.api.types.is_string_dtype(s)
        or isinstance(s.dtype, pd.CategoricalDtype)
    )


def detect_datetime_columns(df: pd.DataFrame) -> list[str]:
    """把疑似日期的文本列识别出来（解析成功率 > 80% 才算）。"""
    found = []
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            found.append(col)
        elif is_text_like(df[col]):
            sample = df[col].dropna().astype(str)
            if len(sample) < 5:
                continue
            # 纯数字文本（如编号、数量）不应当成日期
            if sample.str.fullmatch(r"[+-]?\d+(\.\d+)?").all():
                continue
            try:
                parsed = pd.to_datetime(sample, errors="coerce", format="mixed")
            except (ValueError, TypeError):
                continue
            if parsed.notna().mean() > 0.8:
                found.append(col)
    return found


def clean_dataframe(df: pd.DataFrame, drop_empty: bool, drop_dups: bool, fill_numeric: bool):
    """按用户勾选的规则清洗数据，返回 (新表, 操作记录列表)。"""
    out = df.copy()
    logs: list[str] = []

    if drop_empty:
        before = len(out)
        out = out.dropna(how="all")
        if before != len(out):
            logs.append(f"删除全空行 {before - len(out)} 行")

    if drop_dups:
        before = len(out)
        out = out.drop_duplicates()
        if before != len(out):
            logs.append(f"删除重复行 {before - len(out)} 行")

    if fill_numeric:
        num_cols = out.select_dtypes(include=np.number).columns
        filled = out[num_cols].isna().sum().sum()
        if filled:
            out[num_cols] = out[num_cols].fillna(out[num_cols].median())
            logs.append(f"数值列缺失值以中位数填充 {filled} 处")

    return out, logs


def fmt_number(x: float) -> str:
    """大数字友好显示：1.23 万 / 4.56 亿。"""
    if x is None or pd.isna(x):
        return "—"
    if abs(x) >= 1e8:
        return f"{x / 1e8:,.2f} 亿"
    if abs(x) >= 1e4:
        return f"{x / 1e4:,.2f} 万"
    return f"{x:,.2f}".rstrip("0").rstrip(".") if abs(x) < 1e6 else f"{x:,.0f}"


def kpi_card(label: str, value: str, hint: str = "") -> str:
    return (
        f'<div class="kpi"><div class="label">{label}</div>'
        f'<div class="value">{value}</div>'
        f'<div class="hint">{hint}</div></div>'
    )


def plotly_style(fig: go.Figure, height: int = 460) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        font=dict(family=FONT_STACK, size=13, color="#374151"),
        margin=dict(l=10, r=10, t=50, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        hoverlabel=dict(font_family=FONT_STACK),
    )
    return fig


# ---------------------------------------------------------------------------
# 侧边栏：数据源与筛选
# ---------------------------------------------------------------------------
def sidebar_inputs() -> tuple[pd.DataFrame, str, list[str]]:
    with st.sidebar:
        st.markdown("## 🧭 数据源")
        mode = st.radio(
            "选择数据来源",
            ["使用内置示例数据", "上传我的文件"],
            label_visibility="collapsed",
        )

        if mode == "使用内置示例数据":
            demo_name = st.selectbox("示例数据集", list(DEMO_SOURCES.keys()))
            df = DEMO_SOURCES[demo_name]().copy()
            source_name = demo_name
        else:
            uploaded = st.file_uploader(
                "上传 CSV 或 Excel 文件", type=["csv", "xlsx", "xls"]
            )
            if uploaded is None:
                st.info("还没有文件，先在下方选一套示例数据试试吧 👇")
                st.stop()
            try:
                df = read_uploaded_file(uploaded)
            except Exception as exc:  # noqa: BLE001 - 需要把错误展示给用户
                st.error(f"文件读取失败：{exc}")
                st.stop()
            source_name = uploaded.name

        if df.empty:
            st.warning("这个数据里没有任何行，请换一份数据。")
            st.stop()

        st.divider()
        st.markdown("## 🧹 数据清洗")
        drop_empty = st.checkbox("删除全空行", value=True)
        drop_dups = st.checkbox("删除完全重复的行", value=True)
        fill_numeric = st.checkbox("数值列缺失值按中位数填充", value=False)

        st.divider()
        st.markdown("## 🎚️ 交互筛选")
        df_filtered = df.copy()

        # 日期列：日期范围
        dt_cols = detect_datetime_columns(df_filtered)
        if dt_cols:
            dt_col = st.selectbox("日期列", dt_cols, index=0)
            series = pd.to_datetime(df_filtered[dt_col], errors="coerce")
            if series.notna().any():
                lo, hi = series.min().date(), series.max().date()
                picked = st.date_input("日期范围", value=(lo, hi), min_value=lo, max_value=hi)
                if isinstance(picked, (tuple, list)) and len(picked) == 2:
                    mask = (series.dt.date >= picked[0]) & (series.dt.date <= picked[1])
                    df_filtered = df_filtered[mask.fillna(False)]

        # 分类型列：多选（唯一值 <= 25 才列出）
        cat_cols = [
            c
            for c in df_filtered.columns
            if is_text_like(df_filtered[c])
            and 1 < df_filtered[c].nunique(dropna=True) <= 25
        ]
        for col in cat_cols[:3]:
            options = sorted(df_filtered[col].dropna().unique().tolist())
            chosen = st.multiselect(f"{col}", options, default=options, key=f"ms_{col}")
            if chosen:
                df_filtered = df_filtered[df_filtered[col].isin(chosen)]

        # 数值列：区间滑块（最多 2 个，避免侧边栏过长）
        num_cols_all = df_filtered.select_dtypes(include=np.number).columns
        for col in list(num_cols_all)[:2]:
            vmin = float(df[col].min())
            vmax = float(df[col].max())
            if np.isfinite(vmin) and np.isfinite(vmax) and vmin < vmax:
                lo, hi = st.slider(
                    f"{col} 范围",
                    min_value=vmin,
                    max_value=vmax,
                    value=(vmin, vmax),
                    key=f"sl_{col}",
                )
                df_filtered = df_filtered[
                    df_filtered[col].between(lo, hi) | df_filtered[col].isna()
                ]

        st.divider()
        st.caption(f"当前数据源：**{source_name}**")

    cleaned, logs = clean_dataframe(df_filtered, drop_empty, drop_dups, fill_numeric)
    return cleaned, source_name, logs


# ---------------------------------------------------------------------------
# 各功能页
# ---------------------------------------------------------------------------
def render_overview(df: pd.DataFrame) -> None:
    num_cols = df.select_dtypes(include=np.number).columns.tolist()
    missing_rate = (df.isna().sum().sum() / (df.shape[0] * df.shape[1]) * 100) if df.size else 0
    num_sum = df[num_cols].sum().sum() if num_cols else 0

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(kpi_card("数据行数", f"{len(df):,}", f"共 {df.shape[1]} 列"), unsafe_allow_html=True)
    with c2:
        st.markdown(
            kpi_card("缺失值占比", f"{missing_rate:.2f}%", f"缺失单元格 {int(df.isna().sum().sum()):,} 处"),
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            kpi_card("数值列 / 文本列", f"{len(num_cols)} / {df.shape[1] - len(num_cols)}", "自动类型识别"),
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(kpi_card("数值列合计", fmt_number(num_sum), "全部数值列求和"), unsafe_allow_html=True)

    st.markdown('<div class="section-title">🔍 数据预览</div>', unsafe_allow_html=True)
    upper = max(5, min(200, len(df)))
    n_rows = st.slider("预览行数", 5, upper, min(10, upper), key="preview_rows")
    st.dataframe(df.head(n_rows), **full_width(), height=340)

    with st.expander("📌 字段类型一览"):
        info = pd.DataFrame(
            {
                "列名": df.columns,
                "数据类型": [str(t) for t in df.dtypes],
                "非空数": df.notna().sum().values,
                "缺失数": df.isna().sum().values,
                "唯一值数": [df[c].nunique(dropna=True) for c in df.columns],
                "示例值": [str(df[c].dropna().iloc[0]) if df[c].notna().any() else "—" for c in df.columns],
            }
        )
        st.dataframe(info, **full_width(), hide_index=True)


def build_aggregate(df: pd.DataFrame, x: str, y: str, how: str) -> pd.DataFrame:
    """按 x 聚合 y，返回用于画图的两列表。how 用中文标签，内部映射为 pandas 函数名。"""
    work = df[[x, y]].dropna()
    if how == "计数":
        out = work.groupby(x, as_index=False).size().rename(columns={"size": y})
    else:
        func = {"求和": "sum", "平均": "mean", "最大值": "max", "最小值": "min"}.get(how, "sum")
        out = work.groupby(x, as_index=False)[y].agg(func)
    return out.sort_values(x)


def render_charts(df: pd.DataFrame) -> None:
    num_cols = df.select_dtypes(include=np.number).columns.tolist()
    cat_cols = [c for c in df.columns if c not in num_cols]
    if not num_cols:
        st.info("当前数据没有数值列，暂时无法绘图。")
        return

    left, mid, right = st.columns([1.1, 1.1, 1])
    chart_type = left.selectbox(
        "图表类型",
        ["柱状图", "折线图", "面积图", "散点图", "箱线图", "直方图", "饼图"],
    )
    need_xy = chart_type in {"柱状图", "折线图", "面积图", "散点图", "箱线图", "饼图"}

    x_col = y_col = None
    how = "求和"
    if need_xy:
        if chart_type in {"散点图", "箱线图"}:
            x_options = cat_cols if chart_type == "箱线图" else num_cols
            x_col = mid.selectbox("X 轴", x_options if x_options else num_cols)
        else:
            x_col = mid.selectbox("X 轴（分组维度）", df.columns.tolist())
        y_col = right.selectbox("Y 轴（数值）", num_cols, index=min(1, len(num_cols) - 1))
        if chart_type in {"柱状图", "折线图", "面积图", "饼图"}:
            how = st.radio("聚合方式", ["求和", "平均", "计数", "最大值", "最小值"], horizontal=True)
    else:
        y_col = mid.selectbox("数值列", num_cols)

    color_col = None
    cat_for_color = [c for c in cat_cols if c != x_col and df[c].nunique() <= 12]
    if chart_type in {"柱状图", "折线图", "散点图", "面积图"} and cat_for_color:
        color_col = right.selectbox("颜色分组（可选）", ["不分组"] + cat_for_color)
        color_col = None if color_col == "不分组" else color_col

    fig: go.Figure
    if chart_type == "直方图":
        fig = px.histogram(df, x=y_col, nbins=30, color=color_col, marginal="box")
        fig.update_layout(bargap=0.05)

    elif chart_type == "散点图":
        fig = px.scatter(
            df, x=x_col, y=y_col, color=color_col, opacity=0.75, trendline=None,
            hover_data=[c for c in df.columns if c not in (x_col, y_col)][:4],
        )
        fig.update_traces(marker=dict(size=9, line=dict(width=0.6, color="white")))

    elif chart_type == "箱线图":
        fig = px.box(df, x=x_col, y=y_col, color=color_col, points="outliers")

    elif chart_type == "饼图":
        agg = build_aggregate(df, x_col, y_col, "求和" if how == "求和" else how)
        fig = px.pie(agg, names=x_col, values=y_col, hole=0.45)
        fig.update_traces(textposition="inside", textinfo="percent+label")

    else:
        agg = build_aggregate(df, x_col, y_col, how)
        # X 轴是日期时按时间排序，折线才连贯
        if pd.api.types.is_datetime64_any_dtype(agg[x_col]):
            agg = agg.sort_values(x_col)
        if len(agg) > 60 and chart_type in {"柱状图", "饼图"}:
            agg = agg.nlargest(60, y_col).sort_values(x_col)
            st.caption("类别过多，已只展示数值最大的 60 个分组。")

        if chart_type == "柱状图":
            fig = px.bar(agg, x=x_col, y=y_col, color=color_col if color_col in agg else None,
                         text_auto=".3s")
            fig.update_layout(xaxis_tickangle=-30)
        elif chart_type == "折线图":
            fig = px.line(agg, x=x_col, y=y_col, markers=True,
                          color=color_col if color_col in agg else None)
        else:
            fig = px.area(agg, x=x_col, y=y_col,
                          color=color_col if color_col in agg else None)

    st.plotly_chart(plotly_style(fig), **full_width())

    # 配套数据表，方便核对
    if need_xy and chart_type not in {"散点图", "箱线图", "直方图"}:
        with st.expander("查看绘图所用汇总数据"):
            st.dataframe(build_aggregate(df, x_col, y_col, how), **full_width(), hide_index=True)


def render_correlation(df: pd.DataFrame) -> None:
    num_df = df.select_dtypes(include=np.number)
    if num_df.shape[1] < 2:
        st.info("至少需要 2 个数值列才能做相关性分析。")
        return

    method = st.radio("相关系数", ["pearson", "spearman"], horizontal=True,
                      help="pearson 衡量线性相关，spearman 衡量单调相关，对异常值更稳健。")
    corr = num_df.corr(method=method, numeric_only=True).round(3)

    fig = px.imshow(
        corr, text_auto=".2f", aspect="auto",
        color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
    )
    fig.update_layout(coloraxis_colorbar=dict(title="r"))
    st.plotly_chart(plotly_style(fig, height=520), **full_width())

    # 找出相关性最强的一对字段
    pairs = []
    cols = corr.columns.tolist()
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            pairs.append((cols[i], cols[j], corr.iloc[i, j]))
    if pairs:
        best = max(pairs, key=lambda t: abs(t[2]))
        strength = "强" if abs(best[2]) >= 0.7 else "中等" if abs(best[2]) >= 0.4 else "弱"
        st.success(
            f"相关性最强的一组是 **{best[0]}** 与 **{best[1]}**，"
            f"r = {best[2]:.3f}（{strength}相关，{'正' if best[2] > 0 else '负'}向）。"
        )

    st.markdown('<div class="section-title">📋 描述性统计</div>', unsafe_allow_html=True)
    desc = df.select_dtypes(include=np.number).describe().T.round(3)
    desc.insert(0, "缺失数", df[desc.index].isna().sum().values)
    st.dataframe(desc, **full_width())


def render_export(df: pd.DataFrame, source_name: str) -> None:
    st.markdown('<div class="section-title">⬇️ 导出清洗后的数据</div>', unsafe_allow_html=True)
    csv_bytes = df.to_csv(index=False).encode("utf-8-sig")
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    c1, c2 = st.columns([1, 2])
    with c1:
        st.download_button(
            "下载 CSV（UTF-8，Excel 可直接打开）",
            data=csv_bytes,
            file_name=f"datalens_{stamp}.csv",
            mime="text/csv",
            **full_width(),
        )
    with c2:
        st.caption(
            f"共 {len(df):,} 行 × {df.shape[1]} 列，来源：{source_name}，"
            f"大小约 {len(csv_bytes) / 1024:.1f} KB。"
        )

    st.markdown('<div class="section-title">ℹ️ 关于本项目</div>', unsafe_allow_html=True)
    st.markdown(
        """
本项目为「实验 4」作品：**使用 Streamlit 构建 Web 应用，并通过 GitHub 部署到
Streamlit Community Cloud**。

- **技术栈**：Python 3 + Streamlit + Pandas + NumPy + Plotly
- **代码结构**：单文件 `app.py`，按「数据输入 → 清洗 → 筛选 → 分析 → 导出」组织
- **部署流程**：推送到 GitHub 仓库 → Streamlit Cloud 关联仓库 → 选择 `app.py` → 获得公开域名
- **设计要点**：所有耗时操作使用 `st.cache_data` 缓存；上传文件自动识别 UTF-8 / GBK 编码；
  图表统一字体与配色，适配中文显示

> 提示：本项目不保存任何上传的数据，全部在浏览器会话内处理。
        """
    )


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def main() -> None:
    st.markdown(
        """
<div class="hero">
  <h1>📊 DataLens · 智能数据分析小助手</h1>
  <p>上传一份 CSV / Excel，或者直接用内置示例数据，几十秒内拿到指标看板、交互图表与相关性分析。</p>
  <span class="tag">Streamlit</span>
  <span class="tag">Pandas</span>
  <span class="tag">Plotly 交互图表</span>
  <span class="tag">实验 4 · 云端部署</span>
</div>
        """,
        unsafe_allow_html=True,
    )

    df, source_name, clean_logs = sidebar_inputs()

    if df.empty:
        st.warning("在当前的筛选条件下没有匹配的数据，试着放宽侧边栏的筛选范围吧。")
        st.stop()

    tabs = st.tabs(["🔍 数据概览", "📈 可视化", "🔗 相关性分析", "⬇️ 导出与关于"])
    with tabs[0]:
        if clean_logs:
            st.info("清洗记录：" + "；".join(clean_logs))
        render_overview(df)
    with tabs[1]:
        render_charts(df)
    with tabs[2]:
        render_correlation(df)
    with tabs[3]:
        render_export(df, source_name)

    st.markdown(
        "<div style='text-align:center;color:#9ca3af;font-size:.78rem;margin-top:32px'>"
        "DataLens · 实验 4 · 由 Streamlit 驱动</div>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()