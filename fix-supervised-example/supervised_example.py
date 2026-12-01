"""監督式學習（Supervised Learning）基礎範例：以 Iris 資料集為例。

本範例展示監督式學習的完整流程：
1. 載入資料並檢視
2. 切分訓練集 / 測試集
3. 建立 Pipeline（前處理 + 模型）並訓練多個模型
4. 在測試集上評估（Accuracy、Precision、Recall、F1、Confusion Matrix）
5. 以分層 K-fold 交叉驗證比較泛化能力

執行方式：
    uv run python supervised_example.py
"""

from __future__ import annotations

# 使用非互動式後端，避免在終端機或伺服器環境彈出視窗
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    classification_report,
    confusion_matrix,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

# 為了結果可重現，統一設定亂數種子
RANDOM_STATE = 42


def load_dataset() -> tuple[pd.DataFrame, pd.Series, list[str]]:
    """載入 Iris 資料集，回傳特徵、標籤與類別名稱。"""
    iris = load_iris(as_frame=True)
    X: pd.DataFrame = iris.data
    y: pd.Series = iris.target
    target_names: list[str] = list(iris.target_names)
    return X, y, target_names


def build_models() -> dict[str, Pipeline]:
    """建立多個以 Pipeline 包裝的模型。

    Pipeline 會把「前處理」與「模型」綁在一起，
    避免在切分資料時發生資料洩漏（Data Leakage）。
    """
    return {
        "KNN (k=5)": Pipeline(
            steps=[
                ("scaler", StandardScaler()),
                ("clf", KNeighborsClassifier(n_neighbors=5)),
            ]
        ),
        "Logistic Regression": Pipeline(
            steps=[
                ("scaler", StandardScaler()),
                (
                    "clf",
                    LogisticRegression(max_iter=200, random_state=RANDOM_STATE),
                ),
            ]
        ),
        "Decision Tree": Pipeline(
            steps=[
                # 樹狀模型對尺度不敏感，但保留 scaler 以統一介面
                ("scaler", StandardScaler()),
                ("clf", DecisionTreeClassifier(random_state=RANDOM_STATE)),
            ]
        ),
    }


def print_dataset_overview(
    X: pd.DataFrame, y: pd.Series, target_names: list[str]
) -> None:
    """印出資料集的基本概覽資訊。"""
    print("=== 資料概覽 ===")
    print(f"特徵矩陣形狀（列, 欄）：{X.shape}")
    print(f"標籤形狀：{y.shape}")
    print("\n類別分布（各品種樣本數）：")
    counts = y.value_counts().sort_index()
    for idx, count in counts.items():
        print(f"  {target_names[idx]:<12} : {count}")
    print("\n前 5 筆特徵資料：")
    print(X.head().to_string())


def evaluate_on_test_set(
    models: dict[str, Pipeline],
    X_train: pd.DataFrame,
    X_test: pd.DataFrame,
    y_train: pd.Series,
    y_test: pd.Series,
    target_names: list[str],
) -> list[tuple[str, float, np.ndarray]]:
    """在測試集上訓練並評估所有模型，回傳 (名稱, 準確率, 預測結果)。"""
    results: list[tuple[str, float, np.ndarray]] = []

    for name, model in models.items():
        # 訓練
        model.fit(X_train, y_train)
        # 預測
        y_pred = model.predict(X_test)
        # 評估
        acc = accuracy_score(y_test, y_pred)

        print(f"\n--- {name} ---")
        print(f"測試集準確率 (Accuracy)：{acc:.4f}")
        print("分類報告 (Classification Report)：")
        print(
            classification_report(
                y_test, y_pred, target_names=target_names, digits=4
            )
        )

        results.append((name, float(acc), y_pred))

    return results


def compare_models(results: list[tuple[str, float, np.ndarray]]) -> str:
    """比較各模型準確率，回傳最佳模型名稱。"""
    print("\n=== 模型比較（測試集 Accuracy）===")
    for name, acc, _ in sorted(results, key=lambda r: r[1], reverse=True):
        bar = "#" * int(acc * 20)
        print(f"{name:<22} {acc:.4f}  {bar}")

    best_name = max(results, key=lambda r: r[1])[0]
    print(f"\n最佳模型：{best_name}")
    return best_name


def show_confusion_matrix(
    y_test: pd.Series,
    y_pred: np.ndarray,
    target_names: list[str],
    model_name: str,
) -> None:
    """印出並儲存最佳模型的混淆矩陣。"""
    cm = confusion_matrix(y_test, y_pred)
    print(f"\n{model_name} 的混淆矩陣 (Confusion Matrix)：")
    print(cm)
    print("（列 = 真實類別，欄 = 預測類別）")

    disp = ConfusionMatrixDisplay(
        confusion_matrix=cm, display_labels=target_names
    )
    fig, ax = plt.subplots(figsize=(5, 4))
    disp.plot(ax=ax, cmap="Blues", colorbar=False)
    ax.set_title(f"Confusion Matrix - {model_name}")
    fig.tight_layout()
    output_path = "confusion_matrix.png"
    fig.savefig(output_path, dpi=120)
    plt.close(fig)
    print(f"混淆矩陣圖已儲存至：{output_path}")


def run_cross_validation(
    models: dict[str, Pipeline],
    X: pd.DataFrame,
    y: pd.Series,
) -> None:
    """以分層 K-fold 交叉驗證比較各模型的穩定度。"""
    print("\n=== 5-fold 分層交叉驗證 (Stratified K-Fold) ===")
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    for name, model in models.items():
        scores = cross_val_score(model, X, y, cv=cv, scoring="accuracy")
        print(
            f"{name:<22} CV Accuracy = {scores.mean():.4f} "
            f"(+/-{scores.std():.4f})  各折：{np.round(scores, 3)}"
        )


def main() -> None:
    # 1. 載入資料
    X, y, target_names = load_dataset()
    print_dataset_overview(X, y, target_names)

    # 2. 切分訓練集 / 測試集（stratify 確保類別比例一致）
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.3,
        random_state=RANDOM_STATE,
        stratify=y,
    )
    print(f"\n訓練集大小：{X_train.shape[0]} 筆，測試集大小：{X_test.shape[0]} 筆")

    # 3. 建立模型
    models = build_models()

    # 4. 訓練與評估
    results = evaluate_on_test_set(
        models, X_train, X_test, y_train, y_test, target_names
    )

    # 5. 模型比較
    best_name = compare_models(results)

    # 6. 最佳模型的混淆矩陣
    best_pred = next(r[2] for r in results if r[0] == best_name)
    show_confusion_matrix(y_test, best_pred, target_names, best_name)

    # 7. 交叉驗證
    run_cross_validation(models, X, y)

    print("\n範例執行完畢！請觀察：")
    print("  - 測試集指標 vs 交叉驗證指標是否一致（穩定度）")
    print("  - 不同模型的 Precision / Recall / F1 差異")
    print("  - 混淆矩陣中哪些類別最容易被混淆")


if __name__ == "__main__":
    main()