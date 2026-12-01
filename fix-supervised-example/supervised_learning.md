# Python 監督式學習基礎：從資料到模型評估 🤖

> **課程單元**：機器學習（Machine Learning）— 監督式學習（Supervised Learning）入門  
> **上課日期**：2026-12-01  
> **適用對象**：職能發展學院 Python 程式設計學員（已完成 Python 基礎與函式單元）  
> **環境需求**：Python 3.12+（建議使用 uv 進行套件與環境管理）  
> **配套範例**：[`supervised_example.py`](./supervised_example.py)

---

## 學習目標 🎯

1. **釐清觀念**：搞懂「監督式學習」與「非監督式學習」的差異，以及「分類」與「迴歸」的分野。
2. **掌握流程**：熟悉監督式學習的標準管線：載入資料 → 探索 → 切分 → 前處理 → 訓練 → 預測 → 評估。
3. **學會切分**：理解為何必須把資料切分為訓練集與測試集，以及 `stratify` 的重要性。
4. **運用 Pipeline**：使用 `Pipeline` 把前處理與模型綁定，避免資料洩漏（Data Leakage）。
5. **讀懂指標**：解讀 Accuracy、Precision、Recall、F1-score 與混淆矩陣（Confusion Matrix）。
6. **比較模型**：使用交叉驗證（Cross-Validation）評估模型穩定度。
7. **避開地雷**：辨識初學者最常犯的資料洩漏、過擬合（Overfitting）、只看 Accuracy 等錯誤。

---

## 目錄 (Table of Contents)

- [1. 生活化導讀：什麼是監督式學習？](#1-生活化導讀什麼是監督式學習)
  - [1.1 有標準答案的學習](#11-有標準答案的學習)
  - [1.2 監督式 vs 非監督式](#12-監督式-vs-非監督式)
  - [1.3 分類 vs 迴歸](#13-分類-vs-迴歸)
- [2. 監督式學習的標準流程](#2-監督式學習的標準流程)
  - [2.1 全流程架構圖](#21-全流程架構圖)
  - [2.2 關鍵術語對照表](#22-關鍵術語對照表)
- [3. 資料切分：為什麼不能全部拿來訓練？](#3-資料切分為什麼不能全部拿來訓練)
  - [3.1 訓練集與測試集](#31-訓練集與測試集)
  - [3.2 stratify 的重要性](#32-stratify-的重要性)
- [4. Pipeline 與資料洩漏防範](#4-pipeline-與資料洩漏防範)
- [5. 模型訓練與評估指標](#5-模型訓練與評估指標)
  - [5.1 常見分類模型](#51-常見分類模型)
  - [5.2 混淆矩陣與四大指標](#52-混淆矩陣與四大指標)
  - [5.3 scikit-learn 評估報告](#53-scikit-learn-評估報告)
- [6. 交叉驗證：更可靠的評估](#6-交叉驗證更可靠的評估)
- [7. 初學者最常踩的五大天坑](#7-初學者最常踩的五大天坑)
- [8. 課堂隨堂實作與觀念測驗](#8-課堂隨堂實作與觀念測驗)

---

## 1. 生活化導讀：什麼是監督式學習？

### 1.1 有標準答案的學習

想像一位剛進職能發展學院的 **Python 老師**，要教學生辨識「鳶尾花（Iris）」的品種。他手上有 150 朵花，每一朵都量測了 4 個特徵（花萼長度、花萼寬度、花瓣長度、花瓣寬度），而且每一朵都已經標註好品種（Setosa / Versicolor / Virginica）。

老師的做法是：

1. **先給學生看一部分花（附答案）**，讓學生自己歸納「長這樣的是 Setosa」的規律。
2. **再給學生看沒看過的花（不附答案）**，測試他能不能正確分類。

這就是 **監督式學習（Supervised Learning）** 的核心：**資料附有「標準答案（標籤，Label）」**，模型要學會從特徵推估答案，並能泛化到未見過的資料。

### 1.2 監督式 vs 非監督式

| 類型 | 英文 | 資料是否有標籤 | 典型任務 | 生活比喻 |
| :--- | :--- | :---: | :--- | :--- |
| **監督式學習** | Supervised Learning | ✅ 有 | 分類、迴歸 | 老師批改作業，有標準答案 |
| **非監督式學習** | Unsupervised Learning | ❌ 無 | 分群、降維 | 學生自己把相似的作業分堆 |
| **強化學習** | Reinforcement Learning | 🎮 獎懲 | 遊戲 AI、機器人 | 狗狗學新把戲，做對有零食 |

> [!NOTE]
> 本單元聚焦 **監督式學習**，後續課程會再介紹非監督式與強化學習。

### 1.3 分類 vs 迴歸

監督式學習又分兩大家族：

| 任務 | 英文 | 預測目標 | 範例 |
| :--- | :--- | :--- | :--- |
| **分類** | Classification | 離散類別（0/1/2...） | 鳶尾花品種、垃圾郵件偵測、客戶流失預測 |
| **迴歸** | Regression | 連續數值 | 房價預測、氣溫預測、銷售額預測 |

> [!TIP]
> **判斷技巧**：問自己「答案是『類別』還是『數字』？」  
> - 「是哪一種花？」→ 分類  
> - 「這朵花的花瓣長幾公分？」→ 迴歸

本單元以 **分類** 為主，使用經典的 Iris 資料集。

---

## 2. 監督式學習的標準流程

### 2.1 全流程架構圖

```mermaid
flowchart TD
    A[載入資料 Load Data] --> B[探索性分析 EDA]
    B --> C[切分資料 Train/Test Split]
    C --> D[前處理 Preprocessing]
    D --> E[建立 Pipeline]
    E --> F[訓練模型 Fit]
    F --> G[預測 Predict]
    G --> H[評估 Evaluate]
    H --> I{滿意？}
    I -- 否 --> J[調整模型 / 超參數]
    J --> F
    I -- 是 --> K[交叉驗證 CV]
    K --> L[部署 / 報告]
```

### 2.2 關鍵術語對照表

| 術語 | 英文 | 白話說明 | 在 Iris 範例中的角色 |
| :--- | :--- | :--- | :--- |
| **特徵** | Feature (X) | 模型用來判斷的輸入變數 | 花萼長度、花萼寬度、花瓣長度、花瓣寬度 |
| **標籤** | Label / Target (y) | 我們想預測的答案 | 品種編號 0 / 1 / 2 |
| **樣本** | Sample / Instance | 一筆資料 | 一朵花 |
| **訓練集** | Training Set | 用來讓模型學習的資料 | 70% 的花 |
| **測試集** | Test Set | 用來評估模型的未見資料 | 30% 的花 |
| **模型** | Model | 學到的規律（函式） | KNN、Logistic Regression 等 |
| **過擬合** | Overfitting | 死背訓練資料，遇到新資料就失靈 | 訓練 100%、測試 60% |
| **欠擬合** | Underfitting | 模型太簡單，連訓練資料都學不好 | 訓練 60%、測試 55% |

---

## 3. 資料切分：為什麼不能全部拿來訓練？

### 3.1 訓練集與測試集

如果把全部資料都拿來訓練，模型會「**看到答案**」，評估時就會**高估**真實表現。  
正確做法是：**保留一部分資料完全不讓模型看到，最後用它來模擬真實世界**。

```python
from sklearn.model_selection import train_test_split

X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.3,        # 30% 留作測試
    random_state=42,      # 固定亂數，結果可重現
    stratify=y,           # 保持類別比例
)
```

> [!IMPORTANT]
> **鐵律**：測試集只能在 **最後評估** 時使用一次！  
> 不可以在訓練過程中偷看測試集來調整模型，否則就是「資料洩漏」，評估結果毫無意義。

### 3.2 stratify 的重要性

若資料類別分布不均（例如 90% 是 A、10% 是 B），隨機切分可能導致測試集裡 B 幾乎沒有，評估會失真。  
`stratify=y` 會確保訓練集與測試集的類別比例與原始資料一致。

---

## 4. Pipeline 與資料洩漏防範

### 4.1 什麼是資料洩漏（Data Leakage）？

資料洩漏是指：**測試集的資訊「不小心」流進了訓練過程**。最常見的例子：

- 先對「全部資料」做標準化（`StandardScaler`），再切分 → 測試集的平均值/標準差洩漏到訓練。
- 先做特徵選擇，再切分 → 選到的特徵已經偷看了測試集。

### 4.2 Pipeline 的解法

`Pipeline` 把「前處理」與「模型」打包成一個物件，scikit-learn 會在交叉驗證與切分時**自動只對訓練資料 fit**，測試資料只 transform：

```python
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import KNeighborsClassifier

model = Pipeline(steps=[
    ("scaler", StandardScaler()),          # 前處理
    ("clf", KNeighborsClassifier(n_neighbors=5)),  # 模型
])
```

> [!TIP]
> **最佳實踐**：永遠優先使用 `Pipeline`，即使只有一個前處理步驟。它能讓你的程式碼更安全、更可重現，也更容易做交叉驗證。

---

## 5. 模型訓練與評估指標

### 5.1 常見分類模型

| 模型 | 英文 | 特性 | 適用情境 |
| :--- | :--- | :--- | :--- |
| K 近鄰 | K-Nearest Neighbors (KNN) | 簡單直覺，依賴距離 | 小型資料、特徵尺度相近 |
| 羅吉斯迴歸 | Logistic Regression | 線性、可解釋性高 | 二元/多元分類基準模型 |
| 決策樹 | Decision Tree | 規則可視化、不需標準化 | 需要可解釋性的場景 |
| 隨機森林 | Random Forest | 集成、穩健 | 通用強力模型 |
| 支援向量機 | SVM | 高維度表現佳 | 文字分類、影像 |

### 5.2 混淆矩陣與四大指標

對於二元分類，混淆矩陣（Confusion Matrix）長這樣：

|  | 預測：正 | 預測：負 |
| :--- | :---: | :---: |
| **實際：正** | TP（真陽） | FN（偽陰） |
| **實際：負** | FP（偽陽） | TN（真陰） |

四大指標：

- **Accuracy（準確率）** = (TP + TN) / 全部 → 整體答對比例。
- **Precision（精確率）** = TP / (TP + FP) → 「我說是正的」裡有多少真的正的。
- **Recall（召回率）** = TP / (TP + FN) → 「真的正的」裡我抓到多少。
- **F1-score** = 2 × Precision × Recall / (Precision + Recall) → Precision 與 Recall 的調和平均。

> [!WARNING]
> **類別不平衡時，Accuracy 會騙人！**  
> 若 95% 是負類，模型全部猜「負」也能得到 95% Accuracy，但完全抓不到正類。此時要看 **Precision / Recall / F1**，並考慮使用 `class_weight` 或重新取樣。

### 5.3 scikit-learn 評估報告

```python
from sklearn.metrics import classification_report, confusion_matrix

print(classification_report(y_test, y_pred, target_names=target_names))
print(confusion_matrix(y_test, y_pred))
```

`classification_report` 會自動計算每個類別的 Precision / Recall / F1，以及 macro / weighted 平均。

---

## 6. 交叉驗證：更可靠的評估

單次切分的測試結果可能「剛好」運氣好或運氣差。  
**K-fold 交叉驗證**把資料分成 K 份，轮流用其中一份當測試集，其餘當訓練集，取 K 次的平均，能更穩定地估計模型表現。

```python
from sklearn.model_selection import StratifiedKFold, cross_val_score

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
scores = cross_val_score(model, X, y, cv=cv, scoring="accuracy")
print(f"CV Accuracy = {scores.mean():.4f} (±{scores.std():.4f})")
```

> [!NOTE]
> 使用 `StratifiedKFold` 而非普通 `KFold`，能確保每一折的類別比例與原始資料一致，對分類問題更公平。

---

## 7. 初學者最常踩的五大天坑 (Common Pitfalls)

### 🚫 地雷 1：用測試集訓練（Train on Test）
```python
# ❌ 錯誤：把測試集也拿去 fit
model.fit(X_test, y_test)
```
**後果**：模型「偷看答案」，評估分數虛高，部署後表現崩盤。  
**正確**：只用 `X_train` fit，測試集只做 `predict`。

### 🚫 地雷 2：先標準化再切分（Data Leakage）
```python
# ❌ 錯誤：對全部資料 fit scaler，再切分
scaler.fit(X)
X_scaled = scaler.transform(X)
X_train, X_test = train_test_split(X_scaled, y)
```
**後果**：測試集的統計資訊洩漏到訓練。  
**正確**：用 `Pipeline`，讓 scaler 只在訓練資料上 fit。

### 🚫 地雷 3：忽略特徵尺度（Scale）
KNN、SVM、Logistic Regression 對特徵尺度敏感。若一個特徵是「公分（0–10）」、另一個是「坪數（0–1000）」，距離計算會被大尺度特徵主導。  
**正確**：使用 `StandardScaler` 或 `MinMaxScaler`。

### 🚫 地雷 4：只看 Accuracy
在類別不平衡的資料上，Accuracy 會給出樂觀的錯覺。  
**正確**：同時檢視 Precision / Recall / F1，並畫出混淆矩陣。

### 🚫 地雷 5：過擬合（Overfitting）
模型在訓練集表現極佳、測試集卻很差，代表它「死背」而非「學會」。  
**對策**：簡化模型、增加資料、正則化（Regularization）、交叉驗證、早停（Early Stopping）。

---

## 8. 課堂隨堂實作與觀念測驗

### 測驗一：流程排序（觀念題）

請將以下步驟排成正確順序（填入 1–6）：

- [ ] 在測試集上計算 Accuracy
- [ ] 切分訓練集 / 測試集
- [ ] 載入資料並檢視
- [ ] 建立 Pipeline 並訓練模型
- [ ] 對測試集進行預測
- [ ] 前處理（放在 Pipeline 內）

<details>
<summary>👉 點此展開查看【測驗一答案】</summary>

正確順序：

1. 載入資料並檢視  
2. 切分訓練集 / 測試集  
3. 建立 Pipeline 並訓練模型（前處理在 Pipeline 內完成）  
4. 對測試集進行預測  
5. 在測試集上計算 Accuracy  

> [!TIP]
> 前處理不應獨立在切分之前做，應放在 Pipeline 內，由 scikit-learn 自動管理 fit 範圍。

</details>

---

### 實作題一：比較多個模型

**題目需求**：  
修改 `supervised_example.py`，新增一個 `RandomForestClassifier` 模型到 `build_models()` 中，並觀察：

1. 它的測試集 Accuracy 是否優於 KNN / Logistic Regression / Decision Tree？
2. 它的 5-fold CV Accuracy 是否更穩定（標準差更小）？

<details>
<summary>👉 點此展開查看【實作題一參考修改】</summary>

```python
from sklearn.ensemble import RandomForestClassifier

# 在 build_models() 的 dict 中新增：
"Random Forest": Pipeline(
    steps=[
        ("scaler", StandardScaler()),
        ("clf", RandomForestClassifier(
            n_estimators=100, random_state=RANDOM_STATE
        )),
    ]
),
```

> [!NOTE]
> 隨機森林對特徵尺度不敏感，scaler 可省略；但保留不影響結果，且維持介面一致。

</details>

---

### 實作題二：處理類別不平衡

**題目需求**：  
Iris 資料集其實是平衡的。請自行製造不平衡資料，並比較有無 `class_weight="balanced"` 的差異：

```python
from sklearn.utils import resample

# 思路：保留全部 Setosa，隨機抽樣 Versicolor/Virginica 各 20 筆
```

觀察 Precision / Recall / F1 的變化，並說明為何 Accuracy 不能單獨作為評估指標。

<details>
<summary>👉 點此展開查看【實作題二參考思路】</summary>

```python
import numpy as np
from sklearn.utils import resample

# 以 Iris 為例，製造不平衡資料
X_imb, y_imb = X.copy(), y.copy()

# 保留類別 0 全部，類別 1、2 各抽 20 筆
mask_keep = (y_imb == 0)
for cls in [1, 2]:
    idx = np.where(y_imb == cls)[0]
    chosen = np.random.choice(idx, size=20, replace=False)
    mask_keep[chosen] = True

X_imb = X_imb[mask_keep]
y_imb = y_imb[mask_keep]

# 比較 class_weight=None 與 class_weight="balanced"
for weight in [None, "balanced"]:
    model = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(
            max_iter=200, class_weight=weight, random_state=RANDOM_STATE
        )),
    ])
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    print(f"class_weight={weight}")
    print(classification_report(y_test, y_pred, target_names=target_names))
```

> [!TIP]
> 當類別不平衡時，`class_weight="balanced"` 會自動依類別頻率調整損失權重，讓模型更重視少數類別。

</details>

---

### 實作題三：绘制學習曲線（進階）

**題目需求**：  
使用 `sklearn.model_selection.learning_curve`，畫出 KNN 模型在不同訓練資料量下的訓練分數與驗證分數，觀察是否出現過擬合。

<details>
<summary>👉 點此展開查看【實作題三參考程式】</summary>

```python
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.model_selection import learning_curve

model = Pipeline([
    ("scaler", StandardScaler()),
    ("clf", KNeighborsClassifier(n_neighbors=5)),
])

train_sizes, train_scores, val_scores = learning_curve(
    model, X, y, cv=5, scoring="accuracy",
    train_sizes=np.linspace(0.1, 1.0, 10), random_state=RANDOM_STATE,
)

plt.figure(figsize=(6, 4))
plt.plot(train_sizes, train_scores.mean(axis=1), "o-", label="訓練分數")
plt.plot(train_sizes, val_scores.mean(axis=1), "o-", label="驗證分數")
plt.xlabel("訓練樣本數")
plt.ylabel("Accuracy")
plt.title("KNN 學習曲線")
plt.legend()
plt.tight_layout()
plt.savefig("learning_curve.png", dpi=120)
plt.close()
print("學習曲線已儲存至 learning_curve.png")
```

</details>

---

## 9. 總結心法與複習檢核表 📝

```mermaid
flowchart LR
    A[監督式學習] --> B[有標籤資料]
    B --> C[切分 Train/Test]
    C --> D[Pipeline 防洩漏]
    D --> E[訓練模型]
    E --> F[評估 Accuracy/P/R/F1]
    F --> G[混淆矩陣]
    G --> H[交叉驗證]
    H --> I[比較與部署]
```

* [ ] 能清楚說明監督式 vs 非監督式、分類 vs 迴歸。
* [ ] 知道為何必須切分訓練/測試集，並使用 `stratify`。
* [ ] 能使用 `Pipeline` 綁定前處理與模型，避免資料洩漏。
* [ ] 能解讀 Accuracy、Precision、Recall、F1 與混淆矩陣。
* [ ] 知道類別不平衡時不能只看 Accuracy。
* [ ] 能使用 `cross_val_score` 進行交叉驗證。
* [ ] 能辨識過擬合，並提出對策。

---

*講義製作：職能發展學院（TVDI）Python 課程團隊*  
*授權宣告：供教學與學員課後自修使用*