"""房產資料集：特徵矩陣 X 與標籤向量 y 互動比較 Streamlit 應用程式。"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from charts import (
    build_correlation_bar_chart,
    build_district_comparison_chart,
    build_numeric_feature_chart,
)
from data_utils import (
    COLUMN_LABELS,
    FEATURE_COLUMNS,
    LABEL_COLUMN,
    NUMERIC_FEATURES,
    build_dtypes_table,
    compute_feature_correlations,
    compute_pearson_r,
    describe_correlation,
    filter_dataframe,
    load_raw_data,
    sanitize_dataframe,
    split_features_labels,
    summarize_categorical_feature,
)

st.set_page_config(
    page_title="房產數據結構：特徵 X 與標籤 y 互動比較",
    page_icon=":material/analytics:",
    layout="wide",
)


@st.cache_data
def get_original_data() -> pd.DataFrame:
    """快取讀取原始房產資料集 CSV，避免每次重新執行都讀檔。"""
    return load_raw_data()


def init_session_state() -> None:
    """集中初始化 Session State 狀態。"""
    if "dataset" not in st.session_state:
        base_df = get_original_data()
        st.session_state["dataset"] = base_df.copy()
        st.session_state["editor_base_df"] = base_df.copy()
        st.session_state["editor_version"] = 0


def reset_to_original_data() -> None:
    """還原資料集與所有篩選器至原始 CSV 狀態。"""
    base_df = get_original_data()
    st.session_state["dataset"] = base_df.copy()
    st.session_state["editor_base_df"] = base_df.copy()
    st.session_state["editor_version"] += 1
    for filter_key in ("district_filter", "area_filter", "age_filter", "mrt_filter"):
        st.session_state.pop(filter_key, None)


def render_range_slider(label: str, series: pd.Series, *, step: float, key: str) -> tuple[float, float]:
    """渲染數值區間滑桿，並安全處理單一數值與邊界變動。"""
    lo = float(series.min())
    hi = float(series.max())
    if lo >= hi:
        st.caption(f"{label}：目前僅單一數值 {lo:g}")
        return (lo, hi)

    if key in st.session_state:
        prev_lo, prev_hi = st.session_state[key]
        clamped_lo = max(lo, min(hi, float(prev_lo)))
        clamped_hi = max(clamped_lo, min(hi, float(prev_hi)))
        st.session_state[key] = (clamped_lo, clamped_hi)
    else:
        st.session_state[key] = (lo, hi)

    selected = st.slider(label, min_value=lo, max_value=hi, step=step, key=key)
    return (float(selected[0]), float(selected[1]))


init_session_state()
current_df: pd.DataFrame = st.session_state["dataset"]

# --- 側邊欄：資料篩選與圖表選項 ---
with st.sidebar:
    st.header("資料篩選與控制", icon=":material/tune:")

    if current_df.empty:
        st.warning("目前資料集為空，請重設為原始 CSV。", icon=":material/warning:")
        selected_districts: list[str] = []
        area_range = (0.0, 0.0)
        age_range = (0.0, 0.0)
        mrt_range = (0.0, 0.0)
    else:
        districts = sorted(current_df["行政區域"].unique().tolist())
        if "district_filter" in st.session_state:
            valid_selected = [d for d in st.session_state["district_filter"] if d in districts]
            st.session_state["district_filter"] = valid_selected
        else:
            st.session_state["district_filter"] = districts

        if len(districts) <= 5:
            selected_districts = st.pills(
                "行政區域",
                options=districts,
                selection_mode="multi",
                key="district_filter",
            )
        else:
            selected_districts = st.multiselect(
                "行政區域",
                options=districts,
                key="district_filter",
            )

        area_range = render_range_slider("建築坪數 (坪)", current_df["建築坪數"], step=0.5, key="area_filter")
        age_range = render_range_slider("屋齡 (年)", current_df["屋齡_年"], step=1.0, key="age_filter")
        mrt_range = render_range_slider("捷運距離 (公尺)", current_df["捷運距離_公尺"], step=10.0, key="mrt_filter")

    st.subheader("圖表顯示設定", icon=":material/palette:")
    color_by_district = st.toggle("依「行政區域」分色", value=True, key="color_by_district")
    show_trendline = st.toggle("顯示線性迴歸趨勢線", value=True, key="show_trendline")

    st.button(
        "重設為原始 CSV 資料",
        icon=":material/restart_alt:",
        on_click=reset_to_original_data,
        width="stretch",
    )

filtered_df = filter_dataframe(
    current_df,
    districts=selected_districts,
    area_range=area_range,
    age_range=age_range,
    mrt_range=mrt_range,
)

# --- 主標題與教學定位說明 ---
st.title("房產資料集：特徵矩陣 X 與標籤向量 y 互動比較", icon=":material/analytics:")
st.caption(
    "對應教材 features_labels.ipynb ｜ "
    "特徵矩陣 X（建築坪數、屋齡、行政區域、捷運距離）是模型觀察的輸入條件，標籤向量 y（房屋總價）則是預測目標。"
)

# --- 頂部 KPI 摘要列 ---
X_filtered, y_filtered = split_features_labels(filtered_df)
corr_summary = compute_feature_correlations(filtered_df)

top_feature_name = "—"
top_feature_r_text = "樣本數不足"
if not corr_summary.empty and pd.notna(corr_summary.loc[0, "相關係數_r"]):
    top_feature_name = str(corr_summary.loc[0, "特徵欄位"])
    top_r = float(corr_summary.loc[0, "相關係數_r"])
    top_feature_r_text = f"r = {top_r:+.2f}"

avg_price_text = f"{y_filtered.mean():,.0f} 萬元" if not y_filtered.empty else "—"
shape_text = f"X: {X_filtered.shape} ｜ y: {y_filtered.shape}"

with st.container(horizontal=True):
    st.metric(
        "篩選樣本數",
        f"{len(filtered_df)} 筆",
        f"共 {len(current_df)} 筆",
        border=True,
        height="stretch",
    )
    st.metric(
        "平均房屋總價 (Label y)",
        avg_price_text,
        f"中位數 {y_filtered.median():,.0f} 萬元" if not y_filtered.empty else "無資料",
        border=True,
        height="stretch",
    )
    st.metric(
        "最具線性關聯特徵",
        top_feature_name,
        top_feature_r_text,
        border=True,
        height="stretch",
    )
    st.metric(
        "數據結構形狀 (Shape)",
        shape_text,
        "4 個特徵 vs 1 個標籤",
        border=True,
        height="stretch",
    )

# --- 主分頁導覽 ---
tab_compare, tab_insights, tab_structure = st.tabs(
    [
        ":material/bar_chart: 特徵與標籤比較",
        ":material/insights: 相關性與重點洞察",
        ":material/table_chart: X / y 結構與資料編輯",
    ],
    on_change="rerun",
    key="main_tabs",
)

if tab_compare.open:
    with tab_compare:
        if filtered_df.empty:
            st.warning(
                "目前的篩選條件沒有符合的房產資料，請放寬側邊欄的篩選範圍或按「重設為原始 CSV 資料」。",
                icon=":material/filter_list_off:",
            )
        else:
            st.subheader("數值特徵與標籤並排總覽", icon=":material/grid_view:")
            st.caption("一次觀察三個數值特徵分別與「房屋總價_萬元」的關係方向與斜率趨勢。")

            overview_cols = st.columns(3)
            for col_ui, feat in zip(overview_cols, NUMERIC_FEATURES):
                r_val = compute_pearson_r(filtered_df, feat)
                r_badge = f"r = {r_val:+.2f}" if r_val is not None else "r = N/A"
                with col_ui:
                    with st.container(border=True):
                        st.markdown(f"**{COLUMN_LABELS[feat]}** `{r_badge}`")
                        chart = build_numeric_feature_chart(
                            filtered_df,
                            feat,
                            color_by_district=color_by_district,
                            show_trendline=show_trendline,
                            height=250,
                        )
                        st.altair_chart(
                            chart,
                            alt=f"{feat}與房屋總價的互動散佈圖",
                        )

            st.subheader("單一特徵深度比較", icon=":material/query_stats:")
            selected_feature = st.segmented_control(
                "選擇要深入比較的特徵欄位 (Feature)",
                options=FEATURE_COLUMNS,
                default=FEATURE_COLUMNS[0],
                key="deep_feature_selector",
            )
            if selected_feature is None:
                selected_feature = FEATURE_COLUMNS[0]

            chart_col, detail_col = st.columns([2.2, 1.0])
            with chart_col:
                with st.container(border=True):
                    if selected_feature == "行政區域":
                        deep_chart = build_district_comparison_chart(filtered_df, height=370)
                        st.altair_chart(
                            deep_chart,
                            alt="不同行政區域的房屋總價平均長條圖與個別樣本分佈",
                        )
                    else:
                        deep_chart = build_numeric_feature_chart(
                            filtered_df,
                            selected_feature,
                            color_by_district=color_by_district,
                            show_trendline=show_trendline,
                            height=370,
                            title=f"{COLUMN_LABELS[selected_feature]} vs {COLUMN_LABELS[LABEL_COLUMN]}",
                        )
                        st.altair_chart(
                            deep_chart,
                            alt=f"{selected_feature}對房屋總價的深度互動比較圖",
                        )

            with detail_col:
                with st.container(border=True):
                    st.markdown(f"**特徵解讀：{selected_feature}**")
                    if selected_feature == "行政區域":
                        st.caption("類型：類別特徵（Categorical Feature）")
                        district_stats = summarize_categorical_feature(filtered_df)
                        st.dataframe(
                            district_stats,
                            column_config={
                                "樣本數": st.column_config.NumberColumn("筆數", format="%d"),
                                "平均總價_萬元": st.column_config.NumberColumn("平均總價", format="%,.0f 萬"),
                                "中位數_萬元": None,
                                "最低總價_萬元": None,
                                "最高總價_萬元": None,
                            },
                            hide_index=True,
                            alt="各行政區域平均總價摘要表",
                        )
                        st.info(
                            "類別特徵沒有大小順序之分，比較時通常觀察不同類別之間的「平均總價」與「分佈區間」差異。",
                            title="教學提示",
                            icon=":material/school:",
                        )
                    else:
                        st.caption("類型：數值特徵（Numeric Feature）")
                        r_val = compute_pearson_r(filtered_df, selected_feature)
                        r_display = f"{r_val:+.3f}" if r_val is not None else "無法計算"
                        st.metric("皮爾森相關係數 (r)", r_display)
                        st.table(
                            {
                                "最小值": f"{filtered_df[selected_feature].min():,.1f}",
                                "最大值": f"{filtered_df[selected_feature].max():,.1f}",
                                "平均值": f"{filtered_df[selected_feature].mean():,.1f}",
                                "中位數": f"{filtered_df[selected_feature].median():,.1f}",
                            },
                            border="horizontal",
                            width="stretch",
                        )
                        st.info(
                            describe_correlation(r_val),
                            title="關係解讀",
                            icon=":material/school:",
                        )

if tab_insights.open:
    with tab_insights:
        if filtered_df.empty:
            st.warning("目前無符合篩選條件的資料，無法產生相關性與統計洞察。", icon=":material/info:")
        else:
            left_ins, right_ins = st.columns([1.2, 1.0])
            with left_ins:
                with st.container(border=True):
                    st.subheader("數值特徵與標籤相關係數排行", icon=":material/leaderboard:")
                    corr_chart = build_correlation_bar_chart(corr_summary, height=250)
                    st.altair_chart(
                        corr_chart,
                        alt="各數值特徵與房屋總價相關係數的橫向長條圖",
                    )

            with right_ins:
                with st.container(border=True):
                    st.subheader("數值特徵統計詳表", icon=":material/calculate:")
                    st.dataframe(
                        corr_summary[["顯示名稱", "相關係數_r", "關係方向", "教學解讀"]],
                        column_config={
                            "顯示名稱": st.column_config.TextColumn("特徵欄位"),
                            "相關係數_r": st.column_config.NumberColumn("相關係數 r", format="%+.3f"),
                        },
                        hide_index=True,
                        alt="數值特徵與房屋總價相關係數明細表",
                    )

            with st.container(border=True):
                st.subheader("各行政區域（類別特徵）房屋總價統計", icon=":material/location_city:")
                district_summary = summarize_categorical_feature(filtered_df)
                st.dataframe(
                    district_summary,
                    column_config={
                        "樣本數": st.column_config.NumberColumn("樣本數", format="%d 筆"),
                        "平均總價_萬元": st.column_config.NumberColumn("平均總價", format="%,.1f 萬元"),
                        "中位數_萬元": st.column_config.NumberColumn("中位數總價", format="%,.1f 萬元"),
                        "最低總價_萬元": st.column_config.NumberColumn("最低總價", format="%,.0f 萬元"),
                        "最高總價_萬元": st.column_config.NumberColumn("最高總價", format="%,.0f 萬元"),
                    },
                    hide_index=True,
                    alt="各行政區域房屋總價完整統計表",
                )

if tab_structure.open:
    with tab_structure:
        st.subheader("互動資料編輯器（即時連動圖表與 X / y）", icon=":material/edit_note:")
        st.caption(
            "您可以直接修改儲存格數值，或點擊表格最下方「+」新增房產資料；"
            "新增列請填滿所有 5 個欄位，完成後上方指標與比較圖表會自動更新。"
        )

        edited_raw_df = st.data_editor(
            st.session_state["editor_base_df"],
            key=f"house_editor_{st.session_state['editor_version']}",
            num_rows="dynamic",
            column_config={
                "建築坪數": st.column_config.NumberColumn("建築坪數 (坪)", min_value=1.0, step=0.5, format="%.1f"),
                "屋齡_年": st.column_config.NumberColumn("屋齡 (年)", min_value=0, step=1, format="%d"),
                "行政區域": st.column_config.TextColumn("行政區域"),
                "捷運距離_公尺": st.column_config.NumberColumn("捷運距離 (公尺)", min_value=0, step=10, format="%d"),
                "房屋總價_萬元": st.column_config.NumberColumn("房屋總價 (萬元)", min_value=1, step=10, format="%d"),
            },
            hide_index=False,
            alt="可即時編輯與新增資料的房產資料集表格",
        )

        sanitized_edited = sanitize_dataframe(edited_raw_df)
        if len(edited_raw_df) > len(sanitized_edited):
            st.caption("偵測到尚未填寫完整的列，請補齊所有 5 個欄位後即會納入統計與圖表。")

        if not sanitized_edited.equals(st.session_state["dataset"]):
            st.session_state["dataset"] = sanitized_edited
            st.rerun()

        st.subheader("特徵矩陣 X 與標籤向量 y 拆解對照", icon=":material/splitscreen:")
        x_col, y_col = st.columns([2.6, 1.0])
        with x_col:
            with st.container(border=True):
                st.markdown(f"**特徵矩陣 `X` (2D DataFrame) — `X.shape = {X_filtered.shape}`**")
                st.dataframe(
                    X_filtered,
                    hide_index=False,
                    alt="機器學習特徵矩陣 X 資料表",
                )
        with y_col:
            with st.container(border=True):
                st.markdown(f"**標籤向量 `y` (1D Series) — `y.shape = {y_filtered.shape}`**")
                st.dataframe(
                    y_filtered.to_frame(),
                    hide_index=False,
                    alt="機器學習標籤向量 y 資料表",
                )

        with st.container(border=True):
            st.markdown("**欄位資料型態 (`dtypes`) 與角色說明**")
            dtypes_df = build_dtypes_table(X_filtered, y_filtered)
            st.dataframe(
                dtypes_df,
                hide_index=True,
                alt="特徵與標籤欄位型態對照表",
            )
