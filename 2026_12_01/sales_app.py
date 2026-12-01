"""廣告投放 → 銷售額預測平台（Streamlit 互動式介面）。

提供資料集上傳與探索分析、多種 scikit-learn 迴歸模型訓練與評估、
多演算法橫向比較，以及即時滑桿預算模擬預測功能。
"""

from __future__ import annotations

import io
from typing import Any

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from ml_pipeline import (
    DEFAULT_DATASET_PATH,
    KNOWN_ORDINAL_CATEGORIES,
    MODEL_REGISTRY,
    TrainResult,
    compare_models,
    compute_sensitivity_curve,
    load_dataset,
    predict_single,
    train_and_evaluate,
)

st.set_page_config(
    page_title="廣告銷售額預測平台",
    page_icon=":material/monitoring:",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(ttl="1h", show_spinner=False)
def load_default_dataset() -> pd.DataFrame:
    """快取載入工作區預設的 advSale.csv 資料集。"""
    return load_dataset(DEFAULT_DATASET_PATH)


@st.cache_data(ttl="1h", show_spinner=False)
def load_uploaded_dataset(raw_bytes: bytes) -> pd.DataFrame:
    """快取解析使用者上傳的 CSV 位元組資料。"""
    return load_dataset(io.BytesIO(raw_bytes))


def _ensure_session_defaults(dataset_sig: tuple[Any, ...]) -> None:
    """集中初始化或於切換資料集時重設 st.session_state。"""
    if st.session_state.get("dataset_sig") != dataset_sig:
        st.session_state["dataset_sig"] = dataset_sig
        st.session_state["train_result"] = None
        st.session_state["comparison_df"] = None
        st.session_state["train_error"] = None


def _build_model_params(model_name: str) -> dict[str, Any]:
    """依側邊欄選擇的演算法讀取對應超參數控制項。"""
    if model_name in {"隨機森林 (Random Forest)", "梯度提升 (Gradient Boosting)"}:
        n_estimators = st.slider(
            "樹的數量",
            min_value=50,
            max_value=500,
            value=200,
            step=50,
            key="n_estimators",
        )
        return {"n_estimators": n_estimators}

    if model_name == "神經網路 (MLPRegressor)":
        max_iter = st.slider(
            "最大迭代次數",
            min_value=100,
            max_value=1000,
            value=500,
            step=100,
            key="max_iter",
        )
        return {"max_iter": max_iter}

    st.caption("線性迴歸採用最小平方法擬合，無需額外樹模型超參數。")
    return {}


def _numeric_series(df: pd.DataFrame, col: str) -> pd.Series:
    """將指定欄位安全轉換為浮點數 Series 並移除遺漏值。"""
    return pd.Series(
        pd.to_numeric(df[col], errors="coerce"), index=df.index, dtype="float64"
    ).dropna()


def _ordered_categories(df: pd.DataFrame, col: str) -> list[str]:
    """取得類別欄位的排序清單（若為已知有序欄位則依預設等級順序排列）。"""
    unique_vals = [str(v) for v in df[col].dropna().unique().tolist()]
    if col in KNOWN_ORDINAL_CATEGORIES:
        known = [v for v in KNOWN_ORDINAL_CATEGORIES[col] if v in unique_vals]
        extras = [v for v in unique_vals if v not in known]
        return known + extras
    return sorted(unique_vals)


# --- 側邊欄：資料來源、目標與特徵、模型設定 ---
with st.sidebar:
    st.title("廣告銷售額預測", icon=":material/monitoring:")

    st.markdown("#### ① 資料來源")
    uploaded_file = st.file_uploader(
        "拖放 CSV 檔案，或按「瀏覽檔案」",
        type=["csv"],
        key="csv_uploader",
    )

    if uploaded_file is not None:
        raw_bytes = uploaded_file.getvalue()
        df = load_uploaded_dataset(raw_bytes)
        dataset_name = uploaded_file.name
        dataset_sig: tuple[Any, ...] = (dataset_name, len(raw_bytes), tuple(df.columns))
    else:
        df = load_default_dataset()
        dataset_name = DEFAULT_DATASET_PATH.name
        dataset_sig = (dataset_name, len(df), tuple(df.columns))

    _ensure_session_defaults(dataset_sig)
    st.caption(f"目前資料：**{dataset_name}** ・ {len(df):,} 筆 × {len(df.columns)} 欄")

    st.divider()
    st.markdown("#### ② 目標與特徵")

    all_columns = df.columns.tolist()
    numeric_candidates = [
        col for col in all_columns if pd.api.types.is_numeric_dtype(df[col])
    ]
    if not numeric_candidates:
        st.error("資料集中找不到數值欄位作為預測目標。", title="資料格式錯誤")
        st.stop()

    default_target = "銷售額" if "銷售額" in numeric_candidates else numeric_candidates[-1]
    target_col = st.selectbox(
        "目標欄位 (預測對象)",
        options=numeric_candidates,
        index=numeric_candidates.index(default_target),
        key="target_col",
    )

    available_features = [col for col in all_columns if col != target_col]
    feature_cols = st.multiselect(
        "特徵欄位",
        options=available_features,
        default=available_features,
        key="feature_cols",
    )

    if "網紅廣告" in feature_cols:
        st.caption("「網紅廣告」為類別欄位，將自動編碼（順序：小於一萬 → 大於百萬）")
    else:
        st.caption("類別特徵將自動進行編碼，數值特徵將自動進行標準化。")

    st.divider()
    st.markdown("#### ③ 模型設定")

    model_names = list(MODEL_REGISTRY.keys())
    selected_model = st.selectbox(
        "演算法",
        options=model_names,
        index=1,
        key="selected_model",
    )
    model_params = _build_model_params(selected_model)

    test_ratio_pct = st.slider(
        "測試集比例",
        min_value=10,
        max_value=40,
        value=20,
        step=5,
        format="%d%%",
        key="test_ratio_pct",
    )

    train_clicked = st.button(
        "開始訓練模型",
        type="primary",
        width="stretch",
        icon=":material/model_training:",
        key="train_button",
    )


# --- 觸發模型訓練（首次自動訓練預設模型，或按下按鈕時重新訓練） ---
should_train = train_clicked or (st.session_state.get("train_result") is None)
if should_train:
    if not feature_cols:
        st.session_state["train_error"] = "請在左側邊欄至少選擇一個特徵欄位再進行訓練。"
    else:
        try:
            with st.spinner("正在訓練模型與計算評估指標..."):
                result = train_and_evaluate(
                    df=df,
                    target_col=target_col,
                    feature_cols=feature_cols,
                    model_name=selected_model,
                    test_size=test_ratio_pct / 100.0,
                    model_params=model_params,
                )
            st.session_state["train_result"] = result
            st.session_state["train_error"] = None
        except Exception as exc:  # noqa: BLE001
            st.session_state["train_error"] = f"訓練失敗：{exc}"


# --- 主畫面標題與頁籤 ---
st.title("廣告投放 → 銷售額預測平台")
st.markdown("上傳資料、選擇模型、檢視成效，並用滑桿即時模擬不同預算組合的銷售額。")

tab_overview, tab_eda, tab_train, tab_predict = st.tabs(
    ["資料概覽", "探索分析", "模型訓練與評估", "銷售額預測"]
)

# ==================== 分頁 1：資料概覽 ====================
with tab_overview:
    missing_total = int(df.isna().sum().sum())
    target_mean = float(_numeric_series(df, target_col).mean())

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("總資料筆數", f"{len(df):,}", border=True, height="stretch")
    k2.metric("欄位數量", f"{len(df.columns)}", border=True, height="stretch")
    k3.metric("遺漏值總數", f"{missing_total:,}", border=True, height="stretch")
    k4.metric(f"{target_col}平均值", f"{target_mean:,.2f}", border=True, height="stretch")

    st.space("small")
    with st.container(border=True):
        st.subheader("原始資料預覽（前 200 筆）")
        st.dataframe(
            df.head(200),
            hide_index=True,
            alt="廣告銷售額資料集前 200 筆預覽",
        )

    stat_col, cat_col = st.columns([1.3, 1], gap="medium")
    with stat_col:
        with st.container(border=True, height="stretch"):
            st.subheader("數值欄位敘述性統計")
            desc_df = df.describe().T.reset_index().rename(columns={"index": "欄位"})
            st.dataframe(
                desc_df,
                hide_index=True,
                column_config={
                    "count": st.column_config.NumberColumn("筆數", format="%d"),
                    "mean": st.column_config.NumberColumn("平均數", format="%.2f"),
                    "std": st.column_config.NumberColumn("標準差", format="%.2f"),
                    "min": st.column_config.NumberColumn("最小值", format="%.2f"),
                    "50%": st.column_config.NumberColumn("中位數", format="%.2f"),
                    "max": st.column_config.NumberColumn("最大值", format="%.2f"),
                },
                alt="各數值欄位的平均數、標準差與四分位數統計表",
            )

    with cat_col:
        with st.container(border=True, height="stretch"):
            st.subheader("類別欄位分組摘要")
            cat_columns = [
                col for col in df.columns if not pd.api.types.is_numeric_dtype(df[col])
            ]
            if cat_columns:
                chosen_cat = cat_columns[0]
                grouped = (
                    df.groupby(chosen_cat, dropna=False)[target_col]
                    .agg(["count", "mean"])
                    .reset_index()
                    .rename(columns={"count": "筆數", "mean": f"平均{target_col}"})
                )
                order = _ordered_categories(df, chosen_cat)
                grouped["_order"] = grouped[chosen_cat].map(
                    {val: idx for idx, val in enumerate(order)}
                )
                grouped = grouped.sort_values("_order").drop(columns=["_order"])
                st.dataframe(
                    grouped,
                    hide_index=True,
                    column_config={
                        "筆數": st.column_config.NumberColumn("筆數", format="%d"),
                        f"平均{target_col}": st.column_config.NumberColumn(
                            f"平均{target_col}", format="%.2f"
                        ),
                    },
                    alt=f"依{chosen_cat}分組的資料筆數與平均{target_col}",
                )
            else:
                st.info("目前資料集沒有文字類別欄位。")


# ==================== 分頁 2：探索分析 ====================
with tab_eda:
    eda_numeric_features = [
        col
        for col in df.columns
        if col != target_col and pd.api.types.is_numeric_dtype(df[col])
    ]
    eda_cat_features = [
        col for col in df.columns if not pd.api.types.is_numeric_dtype(df[col])
    ]

    eda_left, eda_right = st.columns([1.4, 1], gap="medium")

    with eda_left:
        with st.container(border=True, height="stretch"):
            st.subheader("廣告預算與銷售額散佈關係")
            if eda_numeric_features:
                if len(eda_numeric_features) <= 5:
                    x_feature = st.segmented_control(
                        "選擇橫軸廣告管道",
                        options=eda_numeric_features,
                        default=eda_numeric_features[0],
                        key="eda_x_feature",
                    )
                    if x_feature is None:
                        x_feature = eda_numeric_features[0]
                else:
                    x_feature = st.selectbox(
                        "選擇橫軸廣告管道",
                        options=eda_numeric_features,
                        key="eda_x_feature_select",
                    )

                sample_df = df.sample(min(1500, len(df)), random_state=42)
                color_encoding: Any = (
                    alt.Color(f"{eda_cat_features[0]}:N", title=eda_cat_features[0])
                    if eda_cat_features
                    else alt.value("#1D4ED8")
                )
                tooltip_cols = [x_feature, target_col] + (
                    [eda_cat_features[0]] if eda_cat_features else []
                )
                scatter_eda = (
                    alt.Chart(sample_df)
                    .mark_circle(size=45, opacity=0.65)
                    .encode(
                        x=alt.X(f"{x_feature}:Q", title=x_feature),
                        y=alt.Y(f"{target_col}:Q", title=target_col),
                        color=color_encoding,
                        tooltip=tooltip_cols,
                    )
                    .properties(height=320)
                )
                st.altair_chart(
                    scatter_eda,
                    alt=f"{x_feature}與{target_col}的散佈圖",
                )
                st.caption("為維持互動流暢度，散佈圖最多隨機抽樣顯示 1,500 筆資料點。")
            else:
                st.info("沒有可用的數值特徵可繪製散佈圖。")

    with eda_right:
        with st.container(border=True, height="stretch"):
            st.subheader(f"數值特徵與{target_col}相關係數")
            if eda_numeric_features:
                corr_series = (
                    df[eda_numeric_features]
                    .corrwith(_numeric_series(df, target_col))
                    .dropna()
                )
                corr_df = (
                    corr_series.reset_index()
                    .rename(columns={"index": "特徵", 0: "相關係數"})
                    .sort_values("相關係數", ascending=False)
                )
                corr_chart = (
                    alt.Chart(corr_df)
                    .mark_bar(cornerRadiusEnd=4)
                    .encode(
                        x=alt.X("相關係數:Q", scale=alt.Scale(domain=[0, 1])),
                        y=alt.Y("特徵:N", sort="-x", title=None),
                        color=alt.value("#1D4ED8"),
                        tooltip=["特徵:N", alt.Tooltip("相關係數:Q", format=".4f")],
                    )
                    .properties(height=240)
                )
                st.altair_chart(
                    corr_chart,
                    alt=f"各數值特徵與{target_col}的皮爾森相關係數長條圖",
                )
                top_corr_name = str(corr_df.iloc[0]["特徵"])
                top_corr_val = float(corr_df.iloc[0]["相關係數"])
                st.caption(
                    f"相關性最高為「{top_corr_name}」（r = {top_corr_val:.4f}），越接近 1 代表線性正相關越強。"
                )

    if eda_cat_features:
        cat_name = eda_cat_features[0]
        with st.container(border=True):
            st.subheader(f"不同「{cat_name}」等級的{target_col}分佈")
            cat_order = _ordered_categories(df, cat_name)
            box_chart = (
                alt.Chart(df)
                .mark_boxplot(extent="min-max")
                .encode(
                    x=alt.X(f"{cat_name}:N", sort=cat_order, title=cat_name),
                    y=alt.Y(f"{target_col}:Q", title=target_col),
                    color=alt.Color(f"{cat_name}:N", sort=cat_order, legend=None),
                )
                .properties(height=260)
            )
            st.altair_chart(
                box_chart,
                alt=f"不同{cat_name}等級的{target_col}箱型分佈圖",
            )


# ==================== 分頁 3：模型訓練與評估 ====================
with tab_train:
    train_error: str | None = st.session_state.get("train_error")
    active_result: TrainResult | None = st.session_state.get("train_result")

    if train_error:
        st.error(train_error, title="無法完成訓練")
    elif active_result is not None:
        st.caption(
            f"目前模型：**{active_result.model_name}**（訓練耗時 {active_result.train_seconds:.2f} 秒）"
        )

        # KPI 指標列（與草圖 4 張卡片一致，設定 height="stretch" 保持等高）
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("R² 決定係數", f"{active_result.r2:.4f}", border=True, height="stretch")
        m2.metric("RMSE", f"{active_result.rmse:.2f}", border=True, height="stretch")
        m3.metric("MAE", f"{active_result.mae:.2f}", border=True, height="stretch")
        m4.metric(
            "訓練 / 測試筆數",
            f"{active_result.train_count:,} / {active_result.test_count:,}",
            border=True,
            height="stretch",
        )

        st.space("small")

        # 雙欄圖表列：預測值 vs 實際值 + 特徵重要度
        chart_left, chart_right = st.columns(2, gap="medium")

        with chart_left:
            with st.container(border=True, height="stretch"):
                st.markdown("#### 預測值 vs 實際值 (測試集)")
                pred_df = active_result.predictions_df
                min_axis = float(min(pred_df["實際值"].min(), pred_df["預測值"].min()))
                max_axis = float(max(pred_df["實際值"].max(), pred_df["預測值"].max()))
                ref_df = pd.DataFrame(
                    {"實際值": [min_axis, max_axis], "預測值": [min_axis, max_axis]}
                )

                points_layer = (
                    alt.Chart(pred_df)
                    .mark_circle(size=42, opacity=0.6, color="#3B82F6")
                    .encode(
                        x=alt.X("實際值:Q", title=f"實際{target_col}"),
                        y=alt.Y("預測值:Q", title=f"預測{target_col}"),
                        tooltip=[
                            alt.Tooltip("實際值:Q", format=".2f"),
                            alt.Tooltip("預測值:Q", format=".2f"),
                            alt.Tooltip("誤差:Q", format="+.2f"),
                        ],
                    )
                )
                ideal_line_layer = (
                    alt.Chart(ref_df)
                    .mark_line(color="#DC2626", strokeDash=[6, 4], strokeWidth=2)
                    .encode(x="實際值:Q", y="預測值:Q")
                )
                combined_pred_chart = (points_layer + ideal_line_layer).properties(height=300)
                st.altair_chart(
                    combined_pred_chart,
                    alt="測試集預測值與實際值散佈圖及完美預測基準虛線",
                )
                st.caption("虛線為完美預測，點越貼近虛線，模型越準。")

        with chart_right:
            with st.container(border=True, height="stretch"):
                st.markdown("#### 特徵重要度")
                imp_df = active_result.feature_importance_df
                imp_chart = (
                    alt.Chart(imp_df)
                    .mark_bar(cornerRadiusEnd=4, color="#2563EB")
                    .encode(
                        x=alt.X(
                            "重要度:Q",
                            title="相對重要度",
                            axis=alt.Axis(format="%"),
                        ),
                        y=alt.Y("特徵:N", sort="-x", title=None),
                        tooltip=[
                            "特徵:N",
                            alt.Tooltip("重要度:Q", format=".2%"),
                        ],
                    )
                    .properties(height=300)
                )
                st.altair_chart(
                    imp_chart,
                    alt="各特徵欄位對銷售額預測的相對重要度水平長條圖",
                )
                top_feat = str(imp_df.iloc[0]["特徵"])
                top_imp = float(imp_df.iloc[0]["重要度"])
                st.caption(
                    f"「{top_feat}」為最主要影響特徵（佔比 {top_imp:.1%}），與資料相關性趨勢一致。"
                )

        st.space("small")

        # 底部卡片：模型比較表 (可多選演算法一次訓練)
        with st.container(border=True):
            st.markdown("#### 模型比較表 (可多選演算法一次訓練)")
            compare_selection = st.pills(
                "選擇要比較的演算法",
                options=model_names,
                selection_mode="multi",
                default=model_names[:3],
                key="compare_pills",
            )

            compare_clicked = st.button(
                "一次訓練並比較所選模型",
                icon=":material/compare_arrows:",
                key="compare_button",
            )

            if compare_clicked:
                if not compare_selection:
                    st.warning("請至少勾選一個演算法再執行比較。")
                else:
                    n_est_param = int(st.session_state.get("n_estimators", 200))
                    with st.spinner("正在一次訓練多個模型並彙整效能..."):
                        comp_df = compare_models(
                            df=df,
                            target_col=target_col,
                            feature_cols=feature_cols,
                            model_names=compare_selection,
                            test_size=test_ratio_pct / 100.0,
                            n_estimators=n_est_param,
                        )
                    st.session_state["comparison_df"] = comp_df

            comparison_df: pd.DataFrame | None = st.session_state.get("comparison_df")
            if comparison_df is not None:
                st.dataframe(
                    comparison_df,
                    hide_index=True,
                    column_config={
                        "R²": st.column_config.NumberColumn("R²", format="%.4f"),
                        "RMSE": st.column_config.NumberColumn("RMSE", format="%.2f"),
                        "MAE": st.column_config.NumberColumn("MAE", format="%.2f"),
                        "訓練時間 (秒)": st.column_config.NumberColumn(
                            "訓練時間 (秒)", format="%.3f"
                        ),
                    },
                    alt="多演算法訓練成效比較表",
                )
            else:
                placeholder_rows = pd.DataFrame(
                    {
                        "模型": [MODEL_REGISTRY[name]["short_name"] for name in model_names[:3]],
                        "R²": ["—", "—", "—"],
                        "RMSE": ["—", "—", "—"],
                        "MAE": ["—", "—", "—"],
                        "訓練時間 (秒)": ["—", "—", "—"],
                    }
                )
                st.dataframe(
                    placeholder_rows,
                    hide_index=True,
                    alt="模型比較表尚未執行時的示意版面",
                )
                st.caption("請點選上方「一次訓練並比較所選模型」按鈕，產生各演算法實際評估數據。")


# ==================== 分頁 4：銷售額預測 ====================
with tab_predict:
    active_result = st.session_state.get("train_result")
    if active_result is None:
        st.info("請先在左側邊欄設定特徵並點擊「開始訓練模型」，即可進行即時預測。")
    else:
        st.badge(
            f"使用模型：{active_result.short_name}（R² = {active_result.r2:.4f}）",
            icon=":material/check_circle:",
            color="blue",
        )

        pred_left, pred_right = st.columns([1, 1.2], gap="medium")
        input_values: dict[str, Any] = {}

        with pred_left:
            with st.container(border=True, height="stretch"):
                st.subheader("預算與投放條件模擬")
                for col in active_result.numeric_features:
                    col_series = _numeric_series(df, col)
                    min_val = float(col_series.min())
                    max_val = float(col_series.max())
                    median_val = float(col_series.median())
                    if np.isclose(min_val, max_val):
                        max_val = min_val + 1.0
                    step_val = max(0.5, round((max_val - min_val) / 100.0, 2))
                    input_values[col] = st.slider(
                        col,
                        min_value=float(round(min_val, 2)),
                        max_value=float(round(max_val, 2)),
                        value=float(round(median_val, 2)),
                        step=step_val,
                        key=f"pred_num_{col}",
                    )

                for col in active_result.categorical_features:
                    options = _ordered_categories(df, col)
                    if 2 <= len(options) <= 5:
                        chosen = st.segmented_control(
                            col,
                            options=options,
                            default=options[0],
                            key=f"pred_cat_{col}",
                        )
                        input_values[col] = chosen if chosen is not None else options[0]
                    else:
                        input_values[col] = st.selectbox(
                            col,
                            options=options,
                            key=f"pred_cat_sel_{col}",
                        )

        with pred_right:
            with st.container(border=True, height="stretch"):
                st.subheader("即時銷售額預測結果")
                predicted_val = predict_single(active_result.pipeline, input_values)
                dataset_avg = float(_numeric_series(df, target_col).mean())
                delta_vs_avg = predicted_val - dataset_avg
                total_budget = sum(
                    float(input_values[col]) for col in active_result.numeric_features
                )

                res_c1, res_c2 = st.columns(2)
                res_c1.metric(
                    f"預估{target_col}",
                    f"{predicted_val:,.2f}",
                    delta=f"{delta_vs_avg:+.2f}（相較全體平均）",
                    border=True,
                    height="stretch",
                )
                res_c2.metric(
                    "模擬數值廣告總預算",
                    f"{total_budget:,.2f}",
                    border=True,
                    height="stretch",
                )

                if active_result.numeric_features:
                    st.space("small")
                    st.markdown("**單一管道預算敏感度分析**")
                    if len(active_result.numeric_features) <= 5:
                        curve_feature = st.segmented_control(
                            "觀察變動管道",
                            options=active_result.numeric_features,
                            default=active_result.numeric_features[0],
                            key="sensitivity_feature",
                        )
                        if curve_feature is None:
                            curve_feature = active_result.numeric_features[0]
                    else:
                        curve_feature = st.selectbox(
                            "觀察變動管道",
                            options=active_result.numeric_features,
                            key="sensitivity_feature_select",
                        )

                    feat_series = _numeric_series(df, curve_feature)
                    curve_df = compute_sensitivity_curve(
                        pipeline=active_result.pipeline,
                        base_input=input_values,
                        feature_name=curve_feature,
                        min_value=float(feat_series.min()),
                        max_value=float(feat_series.max()),
                    )
                    current_point_df = pd.DataFrame(
                        {
                            curve_feature: [float(input_values[curve_feature])],
                            "預估銷售額": [predicted_val],
                        }
                    )

                    line_chart = (
                        alt.Chart(curve_df)
                        .mark_line(color="#1D4ED8", strokeWidth=2.5)
                        .encode(
                            x=alt.X(f"{curve_feature}:Q", title=f"{curve_feature}預算"),
                            y=alt.Y("預估銷售額:Q", title=f"預估{target_col}"),
                            tooltip=[
                                alt.Tooltip(f"{curve_feature}:Q", format=".2f"),
                                alt.Tooltip("預估銷售額:Q", format=".2f"),
                            ],
                        )
                    )
                    marker_chart = (
                        alt.Chart(current_point_df)
                        .mark_point(color="#DC2626", size=110, filled=True)
                        .encode(
                            x=f"{curve_feature}:Q",
                            y="預估銷售額:Q",
                        )
                    )
                    st.altair_chart(
                        (line_chart + marker_chart).properties(height=230),
                        alt=f"固定其他條件下{curve_feature}預算變動對預估{target_col}的敏感度曲線",
                    )
                    st.caption("紅點標記為目前左側滑桿設定的預算位置。")
