# DataLens · 智能数据分析小助手

> 实验 4 作业：使用 Streamlit 构建 Web 应用，并通过 GitHub 部署到 Streamlit Community Cloud。

上传一份 CSV / Excel，或直接使用内置示例数据，几十秒内得到指标看板、交互图表与相关性分析。

## 功能

| 模块 | 说明 |
| --- | --- |
| 数据输入 | 3 套内置示例数据（电商订单 / 学习打卡 / 城市气温），或上传 CSV、Excel |
| 数据清洗 | 删除全空行、删除重复行、数值列按中位数填充缺失值 |
| 交互筛选 | 日期范围、分类多选、数值区间滑块，全部即时生效 |
| 指标看板 | 行数、列数、缺失率、数值列合计、字段类型一览 |
| 可视化 | 柱状图、折线图、面积图、散点图、箱线图、直方图、饼图，支持聚合与颜色分组 |
| 相关性 | Pearson / Spearman 热力图，自动指出相关性最强的一对字段 |
| 导出 | 清洗后的结果一键下载为 UTF-8 CSV |

## 技术栈

- Python 3.9+
- Streamlit（Web 框架）
- Pandas / NumPy（数据处理）
- Plotly（交互图表）

## 目录结构

```
.
├─ app.py                  # 应用主文件（单文件实现全部页面）
├─ requirements.txt        # 依赖清单，Streamlit Cloud 据此安装
├─ .streamlit/config.toml  # 主题配色（靛蓝 + 白底）
├─ data/sample_orders.csv  # 示例 CSV，用来试「上传我的文件」
├─ tests/smoke_test.py     # 无头冒烟测试（Streamlit AppTest，跑遍每个页面）
├─ tests/unit_test.py      # 单元测试（编码识别、日期识别、清洗、聚合）
├─ README.md               # 本文件
└─ 部署与提交说明.md        # 从零部署到拿到域名的完整步骤
```

## 本地运行

```bash
# 1. 创建并激活虚拟环境（可选）
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 启动
streamlit run app.py
```

浏览器会自动打开 <http://localhost:8501>。

## 测试

```bash
# 冒烟测试：跑通三套示例数据、七种图表、筛选与清洗交互
python tests/smoke_test.py

# 单元测试：UTF-8/GBK/BOM/xlsx 读取、日期列识别、清洗、聚合
python tests/unit_test.py
```

两个脚本都不需要打开浏览器，最后会打印「全部通过 ✅」。

## 部署到 Streamlit Community Cloud

完整的图文步骤见 [`部署与提交说明.md`](./部署与提交说明.md)，核心流程：

1. 把本目录推送到 GitHub 公开仓库；
2. 打开 <https://share.streamlit.io>，用 GitHub 账号登录；
3. **New app** → 选择仓库与分支 → Main file path 填 `app.py` → **Deploy**；
4. 等待 1～3 分钟构建完成，得到形如 `https://<app-name>.streamlit.app` 的公开地址。

## 说明

- 上传的数据只在当前浏览器会话内处理，不写入磁盘、不上传第三方。
- 所有计算函数都加了 `@st.cache_data`，重复操作不会重复计算。
- 上传 CSV 时会依次尝试 UTF-8 / GBK / GB18030 编码，中文表格不会乱码。