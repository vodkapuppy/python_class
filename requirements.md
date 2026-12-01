# 專案依賴紀錄（requirements.md）

本檔案記錄各單元資料夾使用的套件，與 `pyproject.toml` / `uv.lock` 保持一致。

## 2026_12_01（神經網路與廣告銷售額預測專案）

- `numpy>=2.5.5`
- `matplotlib>=3.11.2`
- `pandas>=3.1.2`
- `scikit-learn>=1.9.1`
- `streamlit>=1.67.0`

開發測試群組（`dev`）：
- `basedpyright>=1.40.2`
- `jupyterlab-lsp>=5.3.0`
- `pytest>=9.2.0`

安裝與啟動方式：

```bash
cd 2026_12_01
uv sync
uv run streamlit run sales_app.py
```