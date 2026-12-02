# 房產資料集：特徵矩陣 X 與標籤向量 y 互動比較（Streamlit）

本專案對應教材 [`features_labels.ipynb`](../features_labels.ipynb)，透過 Streamlit 與 Vega-Altair 互動圖表協助學員直觀比較機器學習中的**特徵（Features, `X`）**與**標籤（Label, `y`）**。

## 專案結構

- `streamlit_app.py`：主應用程式（側邊欄篩選、KPI 指標、三大分頁與即時資料編輯）
- `data_utils.py`：CSV 載入、`X` / `y` 拆解、篩選與皮爾森相關係數計算
- `charts.py`：Altair 互動散佈圖、趨勢線、行政區域對比圖與相關係數長條圖
- `房產資料集.csv`：原始繁體中文房產資料集
- `.streamlit/config.toml`：支援淺色／深色切換的雙模式儀表板主題

## 啟動方式（使用 `uv`）

請在專案根目錄（`C:\Users\User\Documents\python上課用`）或於可存取上層 `.venv` 的環境中執行：

```bash
uv run streamlit run 2026_12_02/數據結構/streamlit_app/streamlit_app.py
```
