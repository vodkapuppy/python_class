# 2026-12-01 Python 神經網路（Neural Network）由淺至深

本資料夾收錄 **2026-12-01** 上課用的神經網路教學講義與 Jupyter 筆記本範例。

- `neural_network.md`：主講義（Markdown）
- `neural_network.ipynb`：對應的可執行範例筆記本
- `advSale.csv`：廣告投放與銷售額預測資料集（4,500 筆 × 5 欄）
- `ml_pipeline.py`：基於 `scikit-learn` + `pandas` 的迴歸訓練、評估與預測核心模組
- `sales_app.py`：廣告銷售額預測 Streamlit 互動式儀表板介面

## 環境設定

```bash
cd 2026_12_01
uv sync
uv run jupyter lab
```

### 啟動廣告銷售額預測 Streamlit 介面

```bash
cd 2026_12_01
uv run streamlit run sales_app.py
```

## 主要依賴

- `numpy`：數值計算與矩陣運算
- `matplotlib`：繪製損失曲線與決策邊界
- `pandas`：表格式資料載入、整理與統計分析
- `scikit-learn`：前處理管線與迴歸模型訓練評估
- `streamlit`：互動式機器學習儀表板介面

---
*維護者：職能發展學院 Python 課程團隊*