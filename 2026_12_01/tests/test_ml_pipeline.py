"""ml_pipeline 模組的單元測試。"""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from ml_pipeline import (  # noqa: E402
    DEFAULT_DATASET_PATH,
    MODEL_REGISTRY,
    compare_models,
    compute_sensitivity_curve,
    load_dataset,
    predict_single,
    train_and_evaluate,
)


def test_load_default_dataset_shape_and_columns() -> None:
    """驗證 advSale.csv 筆數、欄位數與欄位名稱正確。"""
    df = load_dataset(DEFAULT_DATASET_PATH)
    assert df.shape == (4500, 5)
    assert list(df.columns) == [
        "電視廣告",
        "廣播廣告",
        "社群媒體廣告",
        "網紅廣告",
        "銷售額",
    ]


@pytest.mark.parametrize("model_name", list(MODEL_REGISTRY.keys()))
def test_train_and_evaluate_all_models(model_name: str) -> None:
    """所有註冊的迴歸模型皆應成功訓練並於 advSale.csv 達成高 R² 表現。"""
    df = load_dataset(DEFAULT_DATASET_PATH)
    feature_cols = ["電視廣告", "廣播廣告", "社群媒體廣告", "網紅廣告"]

    params = {}
    if model_name in {"隨機森林 (Random Forest)", "梯度提升 (Gradient Boosting)"}:
        params = {"n_estimators": 50}
    elif model_name == "神經網路 (MLPRegressor)":
        params = {"max_iter": 200}

    result = train_and_evaluate(
        df=df,
        target_col="銷售額",
        feature_cols=feature_cols,
        model_name=model_name,
        test_size=0.2,
        model_params=params,
    )

    assert result.train_count == 3600
    assert result.test_count == 900
    assert result.r2 > 0.95
    assert result.rmse > 0.0
    assert result.mae > 0.0
    assert list(result.feature_importance_df.columns) == ["特徵", "重要度"]
    assert len(result.feature_importance_df) == 4
    assert result.feature_importance_df.iloc[0]["特徵"] == "電視廣告"


def test_compare_models_returns_sorted_table() -> None:
    """驗證多模型比較表包含必要欄位且依 R² 由高到低排序。"""
    df = load_dataset(DEFAULT_DATASET_PATH)
    models = ["線性迴歸 (Linear Regression)", "隨機森林 (Random Forest)"]
    comp_df = compare_models(
        df=df,
        target_col="銷售額",
        feature_cols=["電視廣告", "廣播廣告", "社群媒體廣告", "網紅廣告"],
        model_names=models,
        test_size=0.2,
        n_estimators=50,
    )

    assert list(comp_df.columns) == ["模型", "R²", "RMSE", "MAE", "訓練時間 (秒)"]
    assert len(comp_df) == 2
    assert comp_df.iloc[0]["R²"] >= comp_df.iloc[1]["R²"]


def test_predict_single_and_sensitivity_curve() -> None:
    """驗證單筆預測與電視廣告預算敏感度曲線具正相關單調遞增趨勢。"""
    df = load_dataset(DEFAULT_DATASET_PATH)
    result = train_and_evaluate(
        df=df,
        target_col="銷售額",
        feature_cols=["電視廣告", "廣播廣告", "社群媒體廣告", "網紅廣告"],
        model_name="線性迴歸 (Linear Regression)",
        test_size=0.2,
    )

    low_input = {
        "電視廣告": 20.0,
        "廣播廣告": 15.0,
        "社群媒體廣告": 3.0,
        "網紅廣告": "一萬到十萬",
    }
    high_input = {**low_input, "電視廣告": 90.0}

    low_pred = predict_single(result.pipeline, low_input)
    high_pred = predict_single(result.pipeline, high_input)
    assert high_pred > low_pred

    curve_df = compute_sensitivity_curve(
        pipeline=result.pipeline,
        base_input=low_input,
        feature_name="電視廣告",
        min_value=10.0,
        max_value=100.0,
        steps=10,
    )
    assert len(curve_df) == 10
    assert curve_df["預估銷售額"].iloc[-1] > curve_df["預估銷售額"].iloc[0]
