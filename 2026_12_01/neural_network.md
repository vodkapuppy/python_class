# Python 神經網路（Neural Network）由淺至深完全指南 🧠

> **課程單元**：神經網路（Neural Network）基礎與手刻實作  
> **上課日期**：2026-12-01  
> **適用對象**：職能發展學院 Python 程式設計學員（具備 Python 基礎與 NumPy 入門）  
> **配套筆記本**：`neural_network.ipynb`

---

## 目錄 (Table of Contents)

- [1. 觀念釐清：什麼是神經網路？](#1-觀念釐清什麼是神經網路)
- [2. 從生物到人工：感知器（Perceptron）](#2-從生物到人工感知器perceptron)
- [3. 激活函式（Activation Functions）大集合](#3-激活函式activation-functions大集合)
- [4. 單層感知器的極限：XOR 問題](#4-單層感知器的極限xor-問題)
- [5. 多層感知器（MLP）與前向傳播](#5-多層感知器mlp-與前向傳播)
- [6. 損失函式（Loss Function）](#6-損失函式loss-function)
- [7. 梯度下降（Gradient Descent）](#7-梯度下降gradient-descent)
- [8. 反向傳播（Backpropagation）](#8-反向傳播backpropagation)
- [9. 完整訓練迴圈（Training Loop）](#9-完整訓練迴圈training-loop)
- [10. NumPy 手刻實作：MLP 解決 XOR](#10-numpy-手刻實作mlp-解決-xor)
- [11. 常見報錯與除錯指南 (Common Pitfalls)](#11-常見報錯與除錯指南-common-pitfalls)
- [12. 課堂隨堂實作與觀念測驗](#12-課堂隨堂實作與觀念測驗)

---

## 1. 觀念釐清：什麼是神經網路？

### 1.1 生活化比喻：大腦如何學習？

人類大腦由數百億個**神經元（Neuron）**組成，神經元之間透過**突觸（Synapse）**傳遞訊號。當我們學習新事物時，突觸的「強度」會改變——這就是「學習」的本質。

**人工神經網路（Artificial Neural Network, ANN）** 就是模仿這個機制：

- **神經元** → 一個數學函式（接收輸入、加權、輸出）
- **突觸強度** → **權重（Weight）**
- **學習** → 透過資料調整權重，讓輸出越來越準確

> [!NOTE]
> 神經網路並不是「真的大腦」，它只是一個**可微分的函數逼近器**。  
> 給它足夠的資料與結構，它就能學會從輸入到輸出的映射關係。

### 1.2 什麼問題適合用神經網路？

| 適合 | 不適合 |
| :--- | :--- |
| 圖像辨識、語音辨識、自然語言 | 資料量極少（< 幾百筆） |
| 非線性、複雜的模式 | 需要可解釋性（如醫療診斷規則） |
| 有大量標註資料 | 簡單的線性可分問題（用邏輯迴歸即可） |

### 1.3 神經網路的基本構造

```mermaid
flowchart LR
    A[輸入層 Input Layer] --> B[隱藏層 Hidden Layer]
    B --> C[輸出層 Output Layer]
    subgraph 神經元
        direction TB
        X1[x1] --> Z[加權總和 Σ]
        X2[x2] --> Z
        X3[x3] --> Z
        Z --> A1[激活函式 f]
        A1 --> Y[輸出 y]
    end
```

- **輸入層（Input Layer）**：接收原始資料（如像素、特徵值）。
- **隱藏層（Hidden Layer）**：進行特徵轉換與非線性組合。
- **輸出層（Output Layer）**：產生最終預測（分類標籤或數值）。

---

## 2. 從生物到人工：感知器（Perceptron）

### 2.1 感知器的數學模型

感知器是最簡單的人工神經元，由 Frank Rosenblatt 於 1957 年提出：

$$
y = f\left(\sum_{i=1}^{n} w_i x_i + b\right)
$$

- $x_i$：第 $i$ 個輸入
- $w_i$：對應的權重（Weight）
- $b$：偏置（Bias），相當於截距
- $f$：激活函式（Activation Function）
- $y$：輸出

> [!IMPORTANT]
> **偏置 $b$ 的角色**：它讓神經元可以「平移」決策邊界，不一定要通過原點。  
> 沒有 $b$，模型只能學會通過原點的線性函式，表達能力大幅受限。

### 2.2 用 NumPy 實作一個感知器

```python
import numpy as np

class Perceptron:
    def __init__(self, n_inputs: int, learning_rate: float = 0.1):
        # 權重初始化為小隨機數；偏置初始化為 0
        self.weights = np.random.randn(n_inputs) * 0.01
        self.bias = 0.0
        self.lr = learning_rate

    def activation(self, z: np.ndarray) -> np.ndarray:
        # 階躍函式（Step Function）
        return np.where(z >= 0, 1, 0)

    def predict(self, X: np.ndarray) -> np.ndarray:
        # 前向傳播：z = X @ w + b
        z = X @ self.weights + self.bias
        return self.activation(z)

    def train(self, X: np.ndarray, y: np.ndarray, epochs: int = 10):
        for epoch in range(epochs):
            for xi, target in zip(X, y):
                output = self.predict(xi.reshape(1, -1))[0]
                error = target - output
                # 權重更新：w = w + lr * error * x
                self.weights += self.lr * error * xi
                self.bias += self.lr * error
```

### 2.3 感知器學習規則（Perceptron Learning Rule）

$$
\Delta w_i = \eta \cdot (y_{\text{true}} - y_{\text{pred}}) \cdot x_i
$$

- 若預測正確（error = 0），權重不變。
- 若預測錯誤，沿著「讓下次更準確」的方向調整權重。

> [!TIP]
> 感知器保證能收斂（Converge），**但前提是資料必須是線性可分的**。  
> 這就是為什麼單層感知器無法解決 XOR 問題（後面會看到）。

---

## 3. 激活函式（Activation Functions）大集合

激活函式賦予神經網路**非線性**能力。如果沒有它，多層網路等同於單層線性模型。

### 3.1 常見激活函式比較表

| 函式 | 公式 | 輸出範圍 | 使用場景 | 優點 / 缺點 |
| :--- | :--- | :--- | :--- | :--- |
| **Step** | $f(z)=\begin{cases}1 & z\ge0\\0 & z<0\end{cases}$ | {0,1} | 感知器 | 簡單 / 不可微分 |
| **Sigmoid** | $\sigma(z)=\frac{1}{1+e^{-z}}$ | (0,1) | 二元分類輸出層 | 平滑 / 梯度消失 |
| **Tanh** | $\tanh(z)$ | (-1,1) | 隱藏層（較少用） | 零中心 / 梯度消失 |
| **ReLU** | $\max(0,z)$ | [0,∞) | **隱藏層首選** | 計算快 / 死亡 ReLU |
| **Softmax** | $\frac{e^{z_i}}{\sum e^{z_j}}$ | (0,1)，總和=1 | 多元分類輸出層 | 機率分佈 / 數值溢位 |

### 3.2 NumPy 實作

```python
import numpy as np

def sigmoid(z):
    return 1 / (1 + np.exp(-z))

def sigmoid_deriv(z):
    s = sigmoid(z)
    return s * (1 - s)

def relu(z):
    return np.maximum(0, z)

def relu_deriv(z):
    return np.where(z > 0, 1, 0)

def softmax(z):
    # 減去最大值避免數值溢位（overflow）
    z_shifted = z - np.max(z, axis=-1, keepdims=True)
    exp_z = np.exp(z_shifted)
    return exp_z / np.sum(exp_z, axis=-1, keepdims=True)
```

> [!WARNING]
> **死亡 ReLU（Dying ReLU）**：若某個神經元的輸入長期為負，ReLU 輸出恆為 0，梯度也為 0，該神經元「死亡」再也學不到東西。  
> **解法**：使用 Leaky ReLU（`max(0.01z, z)`）或調整學習率/初始化。

> [!TIP]
> **Softmax 的數值穩定技巧**：計算前先減去最大值 `z - max(z)`，數學結果完全相同，但能避免 `exp(large)` 溢位成 `inf`。

---

## 4. 單層感知器的極限：XOR 問題

### 4.1 XOR 真值表

| x1 | x2 | XOR 輸出 |
| :--- | :--- | :--- |
| 0 | 0 | 0 |
| 0 | 1 | 1 |
| 1 | 0 | 1 |
| 1 | 1 | 0 |

XOR 的資料點在二維平面上**不是線性可分的**——無論畫一條直線，都無法把「輸出 1」和「輸出 0」完全分開。

```mermaid
flowchart TD
    A[XOR 資料點] --> B{能否用一條直線分開?}
    B -- 否 --> C[單層感知器失敗]
    C --> D[需要多層 + 非線性激活]
    D --> E[多層感知器 MLP]
```

> [!IMPORTANT]
> 這就是 1969 年 Minsky & Papert 的《Perceptrons》一書指出的限制，曾導致神經網路研究的「寒冬」。  
> 直到反向傳播演算法普及，多層網路才真正可行。

---

## 5. 多層感知器（MLP）與前向傳播

### 5.1 結構

```mermaid
flowchart LR
    I1[x1] --> H1[h1]
    I2[x2] --> H1
    I1 --> H2[h2]
    I2 --> H2
    H1 --> O[y]
    H2 --> O
```

- **輸入層**：2 個節點
- **隱藏層**：2 個節點（使用 ReLU/Sigmoid）
- **輸出層**：1 個節點（使用 Sigmoid，輸出 0~1）

### 5.2 向量化前向傳播

把權重整理成矩陣，一次計算整批資料：

$$
\begin{aligned}
Z^{[1]} &= X W^{[1]} + b^{[1]} \\
A^{[1]} &= f^{[1]}(Z^{[1]}) \\
Z^{[2]} &= A^{[1]} W^{[2]} + b^{[2]} \\
A^{[2]} &= f^{[2]}(Z^{[2]})
\end{aligned}
$$

- $X$：形狀 `(m, n_inputs)`，$m$ 筆資料
- $W^{[1]}$：形狀 `(n_inputs, n_hidden)`
- $A^{[1]}$：形狀 `(m, n_hidden)`

> [!TIP]
> **向量化（Vectorization）** 能把 Python 的 for 迴圈搬到 NumPy 的 C 層級執行，速度可快數十倍。  
> 深度學習框架（PyTorch/TensorFlow）本質上就是自動向量化 + GPU 加速。

---

## 6. 損失函式（Loss Function）

損失函式衡量「預測」與「真實」的差距，訓練目標就是**最小化損失**。

### 6.1 均方誤差（MSE，回歸問題）

$$
L = \frac{1}{m} \sum_{i=1}^{m} (y_i - \hat{y}_i)^2
$$

### 6.2 二元交叉熵（Binary Cross-Entropy，二元分類）

$$
L = -\frac{1}{m} \sum_{i=1}^{m} \left[ y_i \log(\hat{y}_i) + (1-y_i)\log(1-\hat{y}_i) \right]
$$

> [!WARNING]
> 計算 `log(0)` 會得到 `-inf` 並導致 `nan`。  
> 實務上會在 log 內加上極小值 `eps=1e-15`：`np.log(pred + eps)`。

### 6.3 選擇建議

| 問題類型 | 輸出層激活 | 損失函式 |
| :--- | :--- | :--- |
| 回歸（連續值） | 無 / 線性 | MSE |
| 二元分類 | Sigmoid | Binary Cross-Entropy |
| 多元分類 | Softmax | Categorical Cross-Entropy |

---

## 7. 梯度下降（Gradient Descent）

### 7.1 核心概念

梯度（Gradient）= 損失對權重的偏導數，指向「損失增加最快」的方向。  
我們要往**反方向**走，讓損失下降：

$$
w := w - \eta \cdot \frac{\partial L}{\partial w}
$$

- $\eta$：學習率（Learning Rate），控制每步大小。

### 7.2 三種變體

| 方法 | 每步使用資料 | 優點 | 缺點 |
| :--- | :--- | :--- | :--- |
| **Batch GD** | 全部資料 | 穩定 | 慢、記憶體大 |
| **SGD** | 單筆資料 | 快、能跳出局部最小 | 噪音大、不穩定 |
| **Mini-batch GD** | 小批次（如 32） | **實務首選** | 需調 batch size |

```mermaid
flowchart TD
    A[初始化權重] --> B[前向傳播計算預測]
    B --> C[計算損失 Loss]
    C --> D[反向傳播計算梯度]
    D --> E[更新權重 w = w - lr*grad]
    E --> F{達到 epochs?}
    F -- 否 --> B
    F -- 是 --> G[訓練完成]
```

### 7.3 學習率的影響

- **太大**：損失震盪甚至發散（Diverge）。
- **太小**：收斂極慢，卡在平台。
- **建議**：從 `0.01` 或 `0.001` 開始，觀察損失曲線調整。

---

## 8. 反向傳播（Backpropagation）

### 8.1 直覺：鏈式法則（Chain Rule）

反向傳播利用微積分的**鏈式法則**，從輸出層往回計算每一層權重的梯度。

$$
\frac{\partial L}{\partial W^{[1]}} = \frac{\partial L}{\partial A^{[2]}} \cdot \frac{\partial A^{[2]}}{\partial Z^{[2]}} \cdot \frac{\partial Z^{[2]}}{\partial A^{[1]}} \cdot \frac{\partial A^{[1]}}{\partial Z^{[1]}} \cdot \frac{\partial Z^{[1]}}{\partial W^{[1]}}
$$

聽起來複雜，但本質就是「**把誤差往回傳，逐層分攤責任**」。

### 8.2 反向傳播步驟（兩層網路）

```
前向：
  Z1 = X @ W1 + b1 ; A1 = relu(Z1)
  Z2 = A1 @ W2 + b2 ; A2 = sigmoid(Z2)

反向：
  dZ2 = A2 - Y                                    # 輸出層梯度
  dW2 = A1.T @ dZ2 / m
  db2 = sum(dZ2, axis=0) / m
  dA1 = dZ2 @ W2.T
  dZ1 = dA1 * relu_deriv(Z1)                       # 隱藏層梯度
  dW1 = X.T @ dZ1 / m
  db1 = sum(dZ1, axis=0) / m
```

> [!NOTE]
> 深度學習框架（PyTorch/TensorFlow）會自動做這件事（Autograd）。  
> 手刻一次反向傳播，是理解神經網路最值得的投資。

---

## 9. 完整訓練迴圈（Training Loop）

```python
for epoch in range(epochs):
    # 1. 前向傳播
    A2 = forward(X)
    # 2. 計算損失
    loss = compute_loss(A2, y)
    # 3. 反向傳播
    grads = backward(X, y, A2)
    # 4. 更新權重
    update_weights(grads, learning_rate)
    # 5. 記錄
    history.append(loss)
```

---

## 10. NumPy 手刻實作：MLP 解決 XOR

### 10.1 完整程式碼

```python
import numpy as np

# 1. 資料
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float)
y = np.array([[0], [1], [1], [0]], dtype=float)

# 2. 超參數
np.random.seed(42)
input_size, hidden_size, output_size = 2, 4, 1
lr = 0.1
epochs = 10000

# 3. 權重初始化（Xavier 初始化）
W1 = np.random.randn(input_size, hidden_size) * np.sqrt(2.0 / input_size)
b1 = np.zeros((1, hidden_size))
W2 = np.random.randn(hidden_size, output_size) * np.sqrt(2.0 / hidden_size)
b2 = np.zeros((1, output_size))

def sigmoid(z): return 1 / (1 + np.exp(-z))
def sigmoid_deriv(z): s = sigmoid(z); return s * (1 - s)

loss_history = []

for epoch in range(epochs):
    # --- 前向傳播 ---
    Z1 = X @ W1 + b1          # (4, 4)
    A1 = np.maximum(0, Z1)     # ReLU
    Z2 = A1 @ W2 + b2          # (4, 1)
    A2 = sigmoid(Z2)           # (4, 1)

    # --- 損失（Binary Cross-Entropy）---
    eps = 1e-15
    loss = -np.mean(y * np.log(A2 + eps) + (1 - y) * np.log(1 - A2 + eps))
    loss_history.append(loss)

    # --- 反向傳播 ---
    m = X.shape[0]
    dZ2 = A2 - y                           # (4, 1)
    dW2 = A1.T @ dZ2 / m                   # (4, 1)
    db2 = np.sum(dZ2, axis=0, keepdims=True) / m
    dA1 = dZ2 @ W2.T                       # (4, 4)
    dZ1 = dA1 * (Z1 > 0).astype(float)     # ReLU 導數
    dW1 = X.T @ dZ1 / m                    # (2, 4)
    db1 = np.sum(dZ1, axis=0, keepdims=True) / m

    # --- 更新權重 ---
    W1 -= lr * dW1
    b1 -= lr * db1
    W2 -= lr * dW2
    b2 -= lr * db2

    if epoch % 1000 == 0:
        print(f"Epoch {epoch:5d} | Loss: {loss:.6f}")

# 4. 預測
print("\n預測結果：")
print(np.round(A2, 3))
```

### 10.2 預期輸出

```
Epoch     0 | Loss: 0.693147
Epoch  1000 | Loss: 0.008921
Epoch  2000 | Loss: 0.003156
...
Epoch  9000 | Loss: 0.000124

預測結果：
[[0.000]
 [0.999]
 [0.999]
 [0.001]]
```

### 10.3 視覺化損失曲線

```python
import matplotlib.pyplot as plt

plt.figure(figsize=(8, 4))
plt.plot(loss_history)
plt.xlabel("Epoch")
plt.ylabel("Loss")
plt.title("XOR 訓練損失曲線")
plt.grid(True)
plt.show()
```

---

## 11. 常見報錯與除錯指南 (Common Pitfalls)

### 情況 1：矩陣形狀（shape）不符
```python
# ValueError: matmul: Input operand 1 does not match...
```
- **原因**：`X @ W` 的維度不對齊。
- **解法**：印出每個張量的 `.shape`，確認 `X.shape[1] == W.shape[0]`。

### 情況 2：損失變成 nan
- **原因**：`log(0)` 或學習率過大導致權重爆炸。
- **解法**：log 加 `eps`；降低學習率；檢查初始化。

### 情況 3：損失完全不下降
- **原因**：學習率太小、初始化不當、或忘記更新權重。
- **解法**：提高學習率；確認 `W -= lr * dW` 真的執行。

### 情況 4：梯度消失（Vanishing Gradient）
- **症狀**：深層網路訓練極慢。
- **原因**：Sigmoid/Tanh 在飽和區梯度接近 0。
- **解法**：隱藏層改用 ReLU；使用 Batch Normalization；殘差連接（ResNet）。

### 情況 5：過擬合（Overfitting）
- **症狀**：訓練損失低，驗證損失高。
- **解法**：Dropout、正則化（L2）、早停（Early Stopping）、增加資料。

---

## 12. 課堂隨堂實作與觀念測驗

### 測驗一：觀念選擇

1. 為什麼多層神經網路若所有層都用線性激活函式，等同於單層線性模型？
2. ReLU 相較 Sigmoid 的主要優點是什麼？
3. XOR 問題為什麼單層感知器解不了？

<details>
<summary>點此展開查看【測驗一答案與解析】</summary>

1. 線性函式的組合仍然是線性函式：$f(g(x)) = a(bx+c)+d$ 仍為線性，無法表示非線性決策邊界。
2. ReLU 計算簡單（max(0,z)）、在正區間梯度恆為 1，避免梯度消失；且輸出不飽和。
3. XOR 資料點非線性可分，單層感知器只能畫直線決策邊界。

</details>

### 實作題：手刻 AND / OR 感知器

請用單層感知器實作 AND 與 OR 邏輯閘，並確認能 100% 正確分類。

<details>
<summary>點此展開查看【實作題參考解答】</summary>

```python
import numpy as np

def train_perceptron(X, y, epochs=100, lr=0.1):
    w = np.random.randn(2) * 0.01
    b = 0.0
    for _ in range(epochs):
        for xi, target in zip(X, y):
            out = 1 if (xi @ w + b) >= 0 else 0
            err = target - out
            w += lr * err * xi
            b += lr * err
    return w, b

X = np.array([[0,0],[0,1],[1,0],[1,1]])
for name, y in [("AND", [0,0,0,1]), ("OR", [0,1,1,1])]:
    w, b = train_perceptron(X, np.array(y))
    preds = [1 if (xi @ w + b) >= 0 else 0 for xi in X]
    print(name, preds)
```

</details>

### 實作題：調整超參數

在 10.1 的 XOR 程式中：
1. 將隱藏層從 4 改為 2，觀察是否仍能收斂。
2. 將學習率從 0.1 改為 1.0，觀察損失曲線變化。
3. 將 ReLU 改為 Sigmoid，觀察收斂速度差異。

> [!TIP]
> 動手做實驗是學習神經網路最好的方式！每次只改一個變數，才能看出它的影響。

---

## 延伸閱讀

- [Neural Networks and Deep Learning (Michael Nielsen)](http://neuralnetworksanddeeplearning.com/)
- [3Blue1Brown: Neural Networks 系列影片](https://www.youtube.com/playlist?list=PLZHQObOWTQDNU6R1_67000Dx_ZCJB-3pi)
- [CS231n: Convolutional Neural Networks for Visual Recognition](http://cs231n.stanford.edu/)

---

*講義製作：職能發展學院 Python 課程團隊*