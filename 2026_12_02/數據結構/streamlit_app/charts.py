"""使用 Vega-Altair 繪製特徵與標籤互動比較圖表模組。"""

from __future__ import annotations

import altair as alt
import pandas as pd

from data_utils import COLUMN_LABELS, LABEL_COLUMN

COMMON_TOOLTIPS: list[alt.Tooltip] = [
    alt.Tooltip("行政區域:N", title="行政區域"),
    alt.Tooltip("建築坪數:Q", title="建築坪數 (坪)", format=".1f"),
    alt.Tooltip("屋齡_年:Q", title="屋齡 (年)", format=".0f"),
    alt.Tooltip("捷運距離_公尺:Q", title="捷運距離 (公尺)", format=",.0f"),
    alt.Tooltip("房屋總價_萬元:Q", title="房屋總價 (萬元)", format=",.0f"),
]


def build_numeric_feature_chart(
    df: pd.DataFrame,
    feature_col: str,
    *,
    color_by_district: bool = True,
    show_trendline: bool = True,
    height: int = 340,
    title: str | None = None,
) -> alt.LayerChart | alt.Chart:
    """繪製單一數值特徵與標籤（房屋總價）的散佈圖，可選依行政區域著色與趨勢線。"""
    x_title = COLUMN_LABELS.get(feature_col, feature_col)
    y_title = COLUMN_LABELS[LABEL_COLUMN]

    x_enc = alt.X(f"{feature_col}:Q", title=x_title, scale=alt.Scale(zero=False))
    y_enc = alt.Y(f"{LABEL_COLUMN}:Q", title=y_title, scale=alt.Scale(zero=False))

    scatter_encode: dict[str, object] = {
        "x": x_enc,
        "y": y_enc,
        "tooltip": COMMON_TOOLTIPS,
    }
    if color_by_district:
        scatter_encode["color"] = alt.Color("行政區域:N", title="行政區域")

    points = alt.Chart(df).mark_circle(size=120, opacity=0.9).encode(**scatter_encode)

    layers: list[alt.Chart] = [points]
    if show_trendline and len(df) >= 2 and df[feature_col].nunique() >= 2:
        trend = (
            alt.Chart(df)
            .transform_regression(feature_col, LABEL_COLUMN)
            .mark_line(strokeDash=[6, 4], strokeWidth=2.5, opacity=0.75)
            .encode(x=x_enc, y=y_enc)
        )
        layers.insert(0, trend)

    chart = alt.layer(*layers) if len(layers) > 1 else points
    props: dict[str, object] = {"height": height}
    if title:
        props["title"] = title
    return chart.properties(**props).interactive()


def build_district_comparison_chart(
    df: pd.DataFrame,
    *,
    height: int = 360,
    title: str | None = "行政區域與房屋總價比較（長條為平均總價，圓點為個別樣本）",
) -> alt.LayerChart:
    """繪製類別特徵「行政區域」對房屋總價的平均長條圖與個別樣本點疊加圖。"""
    x_enc = alt.X(
        "行政區域:N",
        title=COLUMN_LABELS["行政區域"],
        sort=alt.EncodingSortField(field=LABEL_COLUMN, op="mean", order="descending"),
    )

    bars = (
        alt.Chart(df)
        .mark_bar(opacity=0.32, cornerRadiusTopLeft=6, cornerRadiusTopRight=6, width=48)
        .encode(
            x=x_enc,
            y=alt.Y(f"mean({LABEL_COLUMN}):Q", title=COLUMN_LABELS[LABEL_COLUMN]),
            color=alt.Color("行政區域:N", title="行政區域"),
            tooltip=[
                alt.Tooltip("行政區域:N", title="行政區域"),
                alt.Tooltip("count():Q", title="樣本數"),
                alt.Tooltip(f"mean({LABEL_COLUMN}):Q", title="平均總價 (萬元)", format=",.1f"),
            ],
        )
    )

    points = (
        alt.Chart(df)
        .mark_circle(size=125, opacity=0.95)
        .encode(
            x=x_enc,
            y=alt.Y(f"{LABEL_COLUMN}:Q", title=COLUMN_LABELS[LABEL_COLUMN]),
            color=alt.Color("行政區域:N", title="行政區域"),
            tooltip=COMMON_TOOLTIPS,
        )
    )

    props: dict[str, object] = {"height": height}
    if title:
        props["title"] = title
    return alt.layer(bars, points).properties(**props)


def build_correlation_bar_chart(
    corr_df: pd.DataFrame,
    *,
    height: int = 240,
) -> alt.LayerChart:
    """繪製各數值特徵與房屋總價的皮爾森相關係數 r 橫向長條圖。"""
    valid_df = corr_df.dropna(subset=["相關係數_r"]).copy()
    if valid_df.empty:
        return (
            alt.Chart(pd.DataFrame({"顯示名稱": [], "相關係數_r": []}))
            .mark_bar()
            .properties(height=height, title="樣本數不足，尚無相關係數資料")
        )

    valid_df["相關係數文字"] = valid_df["相關係數_r"].map(lambda v: f"{v:+.2f}")

    base = alt.Chart(valid_df).encode(
        y=alt.Y("顯示名稱:N", title="數值特徵", sort="-x"),
        x=alt.X(
            "相關係數_r:Q",
            title="皮爾森相關係數 (r)",
            scale=alt.Scale(domain=[-1, 1]),
        ),
    )

    bars = base.mark_bar(cornerRadiusEnd=4, height=28).encode(
        color=alt.Color("關係方向:N", title="方向"),
        tooltip=[
            alt.Tooltip("顯示名稱:N", title="特徵"),
            alt.Tooltip("相關係數_r:Q", title="相關係數 r", format="+.3f"),
            alt.Tooltip("教學解讀:N", title="說明"),
        ],
    )

    text_pos = (
        base.transform_filter(alt.datum["相關係數_r"] >= 0)
        .mark_text(align="left", baseline="middle", dx=6, fontWeight="bold")
        .encode(text="相關係數文字:N")
    )
    text_neg = (
        base.transform_filter(alt.datum["相關係數_r"] < 0)
        .mark_text(align="right", baseline="middle", dx=-6, fontWeight="bold")
        .encode(text="相關係數文字:N")
    )

    zero_rule = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(strokeDash=[4, 4], opacity=0.6).encode(x="x:Q")

    return alt.layer(zero_rule, bars, text_pos, text_neg).properties(
        height=height,
        title="數值特徵與房屋總價之線性相關強度比較",
    )
