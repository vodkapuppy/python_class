"""房產資料集讀取、X／y 拆解與統計分析輔助模組。"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

# 特徵與標籤欄位定義（對應 features_labels.ipynb）
NUMERIC_FEATURES: list[str] = ["建築坪數", "屋齡_年", "捷運距離_公尺"]
CATEGORICAL_FEATURES: list[str] = ["行政區域"]
FEATURE_COLUMNS: list[str] = [*NUMERIC_FEATURES, *CATEGORICAL_FEATURES]
LABEL_COLUMN: str = "房屋總價_萬元"
ALL_COLUMNS: list[str] = [*FEATURE_COLUMNS, LABEL_COLUMN]

# 圖表與介面使用的完整中文單位標籤
COLUMN_LABELS: dict[str, str] = {
    "建築坪數": "建築坪數 (坪)",
    "屋齡_年": "屋齡 (年)",
    "行政區域": "行政區域",
    "捷運距離_公尺": "捷運距離 (公尺)",
    "房屋總價_萬元": "房屋總價 (萬元)",
}

DEFAULT_CSV_PATH: Path = Path(__file__).resolve().parent / "房產資料集.csv"


def load_raw_data(csv_path: Path = DEFAULT_CSV_PATH) -> pd.DataFrame:
    """從 CSV 檔案讀取原始房產資料集，確保欄位型態正確。"""
    df = pd.read_csv(csv_path)
    return sanitize_dataframe(df)


def sanitize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """清理編輯後的資料表：強制轉型數值欄位並過濾不完整列。"""
    cleaned = df.copy()

    # 確保所有必要欄位皆存在
    for col in ALL_COLUMNS:
        if col not in cleaned.columns:
            cleaned[col] = pd.NA

    cleaned = cleaned[ALL_COLUMNS]

    for col in [*NUMERIC_FEATURES, LABEL_COLUMN]:
        cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")

    cleaned["行政區域"] = cleaned["行政區域"].astype("string").str.strip()
    cleaned = cleaned.replace({"行政區域": {"": pd.NA}})

    # 移除任何關鍵欄位為空值的未完成編輯列，避免圖表與統計報錯
    cleaned = cleaned.dropna(subset=ALL_COLUMNS).reset_index(drop=True)
    cleaned["行政區域"] = cleaned["行政區域"].astype(str)
    return cleaned


def split_features_labels(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """依機器學習標準拆分為特徵矩陣 X (2D) 與標籤向量 y (1D)。"""
    X = df[FEATURE_COLUMNS].copy()
    y = df[LABEL_COLUMN].copy()
    return X, y


def filter_dataframe(
    df: pd.DataFrame,
    *,
    districts: list[str],
    area_range: tuple[float, float],
    age_range: tuple[float, float],
    mrt_range: tuple[float, float],
) -> pd.DataFrame:
    """依側邊欄條件篩選房產資料。"""
    if df.empty or not districts:
        return df.iloc[0:0].copy()

    mask = (
        df["行政區域"].isin(districts)
        & df["建築坪數"].between(area_range[0], area_range[1])
        & df["屋齡_年"].between(age_range[0], age_range[1])
        & df["捷運距離_公尺"].between(mrt_range[0], mrt_range[1])
    )
    return df.loc[mask].reset_index(drop=True)


def compute_pearson_r(df: pd.DataFrame, feature_col: str) -> float | None:
    """安全計算單一數值特徵與房屋總價的皮爾森相關係數 r。"""
    if len(df) < 2 or feature_col not in NUMERIC_FEATURES:
        return None
    if df[feature_col].nunique() < 2 or df[LABEL_COLUMN].nunique() < 2:
        return None
    corr = df[feature_col].corr(df[LABEL_COLUMN])
    return None if pd.isna(corr) else float(corr)


def describe_correlation(corr: float | None) -> str:
    """將相關係數轉為學生易懂的教學文字解說。"""
    if corr is None:
        return "樣本數或數值變化不足，無法計算線性相關"
    abs_r = abs(corr)
    direction = "正相關（數值越大，總價傾向越高）" if corr >= 0 else "負相關（數值越大，總價傾向越低）"
    if abs_r >= 0.7:
        strength = "高度"
    elif abs_r >= 0.4:
        strength = "中度"
    elif abs_r >= 0.2:
        strength = "低度"
    else:
        strength = "極微弱"
    return f"{strength}{direction}"


def compute_feature_correlations(df: pd.DataFrame) -> pd.DataFrame:
    """彙整所有數值特徵與標籤的相關係數表，依絕對值由高到低排序。"""
    rows: list[dict[str, object]] = []
    for col in NUMERIC_FEATURES:
        r_val = compute_pearson_r(df, col)
        rows.append(
            {
                "特徵欄位": col,
                "顯示名稱": COLUMN_LABELS[col],
                "相關係數_r": r_val,
                "絕對相關強度": abs(r_val) if r_val is not None else 0.0,
                "關係方向": (
                    "正相關" if (r_val is not None and r_val >= 0) else ("負相關" if r_val is not None else "無")
                ),
                "教學解讀": describe_correlation(r_val),
            }
        )

    corr_df = pd.DataFrame(rows)
    return corr_df.sort_values(by="絕對相關強度", ascending=False).reset_index(drop=True)


def summarize_categorical_feature(
    df: pd.DataFrame,
    category_col: str = "行政區域",
    target_col: str = LABEL_COLUMN,
) -> pd.DataFrame:
    """依類別特徵（如行政區域）彙整標籤房屋總價的統計指標。"""
    if df.empty:
        return pd.DataFrame(columns=[category_col, "樣本數", "平均總價_萬元", "中位數_萬元", "最低總價_萬元", "最高總價_萬元"])

    summary = (
        df.groupby(category_col, as_index=False)[target_col]
        .agg(
            樣本數="count",
            平均總價_萬元="mean",
            中位數_萬元="median",
            最低總價_萬元="min",
            最高總價_萬元="max",
        )
        .sort_values(by="平均總價_萬元", ascending=False)
        .reset_index(drop=True)
    )
    return summary


def build_dtypes_table(X: pd.DataFrame, y: pd.Series) -> pd.DataFrame:
    """建立供教學展示的特徵矩陣 X 與標籤向量 y 欄位型態說明表。"""
    rows = [
        {
            "所屬結構": "特徵矩陣 X",
            "欄位名稱": col,
            "資料型態": str(X[col].dtype),
            "特徵類型": "數值特徵 (Numeric)" if col in NUMERIC_FEATURES else "類別特徵 (Categorical)",
        }
        for col in X.columns
    ]
    rows.append(
        {
            "所屬結構": "標籤向量 y",
            "欄位名稱": str(y.name or LABEL_COLUMN),
            "資料型態": str(y.dtype),
            "特徵類型": "預測目標 (Target / Label)",
        }
    )
    return pd.DataFrame(rows)
