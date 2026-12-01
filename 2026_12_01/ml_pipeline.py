"""廣告銷售額預測機器學習管線模組（scikit-learn + pandas）。

本模組負責純資料前處理、迴歸模型訓練、評估指標計算、多模型比較與即時預測，
刻意不依賴 Streamlit 元件，方便課堂拆解教學與撰寫自動化單元測試。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import time
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

# 預設資料集路徑（與本模組位於同一資料夾）
DEFAULT_DATASET_PATH = Path(__file__).resolve().parent / "advSale.csv"

# 已知具備明確大小的有序類別欄位，依小到大排列以保留數值順序意義
KNOWN_ORDINAL_CATEGORIES: dict[str, list[str]] = {
    "網紅廣告": ["小於一萬", "一萬到十萬", "十萬到百萬", "大於百萬"],
}

# 支援的迴歸演算法對照表（維持顯示名稱、簡短名稱與預設超參數一致）
MODEL_REGISTRY: dict[str, dict[str, Any]] = {
    "線性迴歸 (Linear Regression)": {
        "short_name": "線性迴歸",
        "factory": LinearRegression,
        "default_params": {},
    },
    "隨機森林 (Random Forest)": {
        "short_name": "隨機森林",
        "factory": RandomForestRegressor,
        "default_params": {"n_estimators": 200, "random_state": 42, "n_jobs": -1},
    },
    "梯度提升 (Gradient Boosting)": {
        "short_name": "梯度提升",
        "factory": GradientBoostingRegressor,
        "default_params": {"n_estimators": 200, "learning_rate": 0.08, "random_state": 42},
    },
    "神經網路 (MLPRegressor)": {
        "short_name": "神經網路 MLP",
        "factory": MLPRegressor,
        "default_params": {
            "hidden_layer_sizes": (64, 32),
            "max_iter": 500,
            "random_state": 42,
            "early_stopping": True,
        },
    },
}


@dataclass(frozen=True)
class TrainResult:
    """封裝單一模型訓練與測試集評估結果。"""

    model_name: str
    short_name: str
    pipeline: Pipeline
    train_count: int
    test_count: int
    r2: float
    rmse: float
    mae: float
    train_seconds: float
    predictions_df: pd.DataFrame
    feature_importance_df: pd.DataFrame
    numeric_features: list[str]
    categorical_features: list[str]


def load_dataset(source: Path | str | Any = DEFAULT_DATASET_PATH) -> pd.DataFrame:
    """載入 CSV 資料集，並移除前後多餘空白的欄名。"""
    df = pd.read_csv(source)
    df.columns = [str(col).strip() for col in df.columns]
    return df


def split_feature_types(
    df: pd.DataFrame,
    feature_cols: list[str],
) -> tuple[list[str], list[str]]:
    """將選擇的特徵欄位自動區分為「數值特徵」與「類別特徵」。"""
    numeric_features: list[str] = []
    categorical_features: list[str] = []

    for col in feature_cols:
        if pd.api.types.is_numeric_dtype(df[col]):
            numeric_features.append(col)
        else:
            categorical_features.append(col)

    return numeric_features, categorical_features


def build_preprocessor(
    numeric_features: list[str],
    categorical_features: list[str],
) -> ColumnTransformer:
    """建立兼顧數值標準化與類別編碼的 ColumnTransformer 前處理器。"""
    transformers: list[tuple[str, Any, list[str]]] = []

    if numeric_features:
        # 先以中位數填補遺漏值，再做標準化以利線性模型與神經網路收斂
        numeric_pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
            ]
        )
        transformers.append(("num", numeric_pipeline, numeric_features))

    for idx, col in enumerate(categorical_features):
        if col in KNOWN_ORDINAL_CATEGORIES:
            # 網紅廣告等級具有順序性，採用有序編碼保留級距順序
            cat_pipeline = Pipeline(
                steps=[
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    (
                        "encoder",
                        OrdinalEncoder(
                            categories=[KNOWN_ORDINAL_CATEGORIES[col]],
                            handle_unknown="use_encoded_value",
                            unknown_value=-1,
                        ),
                    ),
                ]
            )
        else:
            # 其餘未知類別欄位採用 One-Hot 編碼，避免強加不存在的大小順序
            cat_pipeline = Pipeline(
                steps=[
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    (
                        "encoder",
                        OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                    ),
                ]
            )
        # sklearn 的轉換器名稱不可包含 "__"，故使用 cat_{idx} 避免保留字衝突
        transformers.append((f"cat_{idx}", cat_pipeline, [col]))

    return ColumnTransformer(transformers=transformers, remainder="drop")


def create_regressor(
    model_name: str,
    model_params: dict[str, Any] | None = None,
) -> Any:
    """依演算法名稱與自訂超參數建立 scikit-learn 迴歸器實例。"""
    if model_name not in MODEL_REGISTRY:
        supported = ", ".join(MODEL_REGISTRY.keys())
        raise ValueError(f"不支援的演算法：{model_name}。可選項目：{supported}")

    spec = MODEL_REGISTRY[model_name]
    merged_params = dict(spec["default_params"])
    if model_params:
        merged_params.update(model_params)
    return spec["factory"](**merged_params)


def _compute_feature_importance(
    pipeline: Pipeline,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    numeric_features: list[str],
    categorical_features: list[str],
) -> pd.DataFrame:
    """計算並正規化回原始特徵層級的特徵重要度（總和為 1）。"""
    preprocessor: ColumnTransformer = pipeline.named_steps["preprocessor"]
    regressor = pipeline.named_steps["regressor"]
    feature_scores: dict[str, float] = {}

    if hasattr(regressor, "feature_importances_"):
        raw_scores = np.asarray(regressor.feature_importances_, dtype=float)
        feature_scores = _aggregate_transformed_scores(
            preprocessor, raw_scores, numeric_features, categorical_features
        )
    elif hasattr(regressor, "coef_"):
        raw_scores = np.abs(np.asarray(regressor.coef_, dtype=float).ravel())
        feature_scores = _aggregate_transformed_scores(
            preprocessor, raw_scores, numeric_features, categorical_features
        )
    else:
        # 對於沒有直接權重屬性的模型（如神經網路），直接對原始欄位做排列重要度
        perm = permutation_importance(
            pipeline,
            X_test,
            y_test,
            n_repeats=5,
            random_state=42,
            n_jobs=-1,
        )
        all_features = numeric_features + categorical_features
        for col, score in zip(all_features, perm.importances_mean, strict=True):
            feature_scores[col] = max(0.0, float(score))

    importance_df = pd.DataFrame(
        {
            "特徵": list(feature_scores.keys()),
            "重要度": list(feature_scores.values()),
        }
    )
    total = float(importance_df["重要度"].sum())
    if total > 0:
        importance_df["重要度"] = importance_df["重要度"] / total

    return importance_df.sort_values("重要度", ascending=False).reset_index(drop=True)


def _aggregate_transformed_scores(
    preprocessor: ColumnTransformer,
    raw_scores: np.ndarray,
    numeric_features: list[str],
    categorical_features: list[str],
) -> dict[str, float]:
    """將編碼後的欄位分數加總對應回原始特徵名稱。"""
    scores: dict[str, float] = {}
    output_indices = preprocessor.output_indices_

    if numeric_features and "num" in output_indices:
        num_slice = output_indices["num"]
        num_values = raw_scores[num_slice]
        for col, val in zip(numeric_features, num_values, strict=True):
            scores[col] = float(val)

    for idx, col in enumerate(categorical_features):
        key = f"cat_{idx}"
        if key in output_indices:
            cat_slice = output_indices[key]
            scores[col] = float(np.sum(raw_scores[cat_slice]))

    return scores


def train_and_evaluate(
    df: pd.DataFrame,
    target_col: str,
    feature_cols: list[str],
    model_name: str,
    test_size: float = 0.2,
    model_params: dict[str, Any] | None = None,
    random_state: int = 42,
) -> TrainResult:
    """切分訓練與測試集、訓練迴歸管線並產出評估指標與圖表資料。"""
    if not feature_cols:
        raise ValueError("請至少選擇一個特徵欄位。")
    if target_col in feature_cols:
        raise ValueError("目標欄位不可同時包含在特徵欄位中。")

    clean_df = df.dropna(subset=[target_col]).copy()
    if len(clean_df) < 10:
        raise ValueError("有效資料筆數不足（至少需 10 筆），無法訓練模型。")

    X = clean_df[feature_cols]
    y = pd.Series(pd.to_numeric(clean_df[target_col], errors="raise"), index=clean_df.index)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )
    X_train_df = pd.DataFrame(X_train, columns=feature_cols)
    X_test_df = pd.DataFrame(X_test, columns=feature_cols)
    y_train_series = pd.Series(y_train)
    y_test_series = pd.Series(y_test)

    numeric_features, categorical_features = split_feature_types(clean_df, feature_cols)
    preprocessor = build_preprocessor(numeric_features, categorical_features)
    regressor = create_regressor(model_name, model_params)

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("regressor", regressor),
        ]
    )

    start_time = time.perf_counter()
    pipeline.fit(X_train_df, y_train_series)
    train_seconds = time.perf_counter() - start_time

    y_pred = pipeline.predict(X_test_df)
    r2 = float(r2_score(y_test_series, y_pred))
    rmse = float(root_mean_squared_error(y_test_series, y_pred))
    mae = float(mean_absolute_error(y_test_series, y_pred))

    predictions_df = pd.DataFrame(
        {
            "實際值": np.asarray(y_test_series, dtype=float),
            "預測值": np.asarray(y_pred, dtype=float),
        }
    )
    predictions_df["誤差"] = predictions_df["預測值"] - predictions_df["實際值"]

    importance_df = _compute_feature_importance(
        pipeline, X_test_df, y_test_series, numeric_features, categorical_features
    )

    return TrainResult(
        model_name=model_name,
        short_name=MODEL_REGISTRY[model_name]["short_name"],
        pipeline=pipeline,
        train_count=len(X_train_df),
        test_count=len(X_test_df),
        r2=r2,
        rmse=rmse,
        mae=mae,
        train_seconds=train_seconds,
        predictions_df=predictions_df,
        feature_importance_df=importance_df,
        numeric_features=numeric_features,
        categorical_features=categorical_features,
    )


def compare_models(
    df: pd.DataFrame,
    target_col: str,
    feature_cols: list[str],
    model_names: list[str],
    test_size: float = 0.2,
    n_estimators: int = 200,
    random_state: int = 42,
) -> pd.DataFrame:
    """一次訓練多個指定演算法，產出模型成效比較表。"""
    if not model_names:
        raise ValueError("請至少選擇一個要比較的演算法。")

    rows: list[dict[str, Any]] = []
    for name in model_names:
        params: dict[str, Any] = {}
        if name in {"隨機森林 (Random Forest)", "梯度提升 (Gradient Boosting)"}:
            params["n_estimators"] = n_estimators

        result = train_and_evaluate(
            df=df,
            target_col=target_col,
            feature_cols=feature_cols,
            model_name=name,
            test_size=test_size,
            model_params=params,
            random_state=random_state,
        )
        rows.append(
            {
                "模型": result.short_name,
                "R²": result.r2,
                "RMSE": result.rmse,
                "MAE": result.mae,
                "訓練時間 (秒)": result.train_seconds,
            }
        )

    return pd.DataFrame(rows).sort_values("R²", ascending=False).reset_index(drop=True)


def predict_single(pipeline: Pipeline, input_values: dict[str, Any]) -> float:
    """依據單筆特徵輸入值回傳模型預測結果。"""
    input_df = pd.DataFrame([input_values])
    prediction = pipeline.predict(input_df)
    return float(prediction[0])


def compute_sensitivity_curve(
    pipeline: Pipeline,
    base_input: dict[str, Any],
    feature_name: str,
    min_value: float,
    max_value: float,
    steps: int = 25,
) -> pd.DataFrame:
    """固定其他特徵，計算單一數值特徵變動時的預測銷售額曲線。"""
    grid = np.linspace(min_value, max_value, steps)
    batch_rows = [{**base_input, feature_name: float(val)} for val in grid]
    batch_df = pd.DataFrame(batch_rows)
    predicted_values = pipeline.predict(batch_df)
    return pd.DataFrame(
        {
            feature_name: grid,
            "預估銷售額": np.asarray(predicted_values, dtype=float),
        }
    )
