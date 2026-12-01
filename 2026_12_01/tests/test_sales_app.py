"""sales_app.py 的 Streamlit AppTest 介面行為測試。"""

from __future__ import annotations

from streamlit.testing.v1 import AppTest


def test_sales_app_initial_render_and_training() -> None:
    """驗證頁面初次載入無例外，並顯示預設模型評估指標與預測結果。"""
    at = AppTest.from_file("../sales_app.py", default_timeout=30).run()
    assert not at.exception

    metric_labels = [m.label for m in at.metric]
    assert "R² 決定係數" in metric_labels
    assert "RMSE" in metric_labels
    assert "MAE" in metric_labels
    assert "訓練 / 測試筆數" in metric_labels
    assert "預估銷售額" in metric_labels


def test_sales_app_switch_model_and_retrain() -> None:
    """驗證在側邊欄切換演算法並點擊「開始訓練模型」可正常重訓。"""
    at = AppTest.from_file("../sales_app.py", default_timeout=30).run()
    assert not at.exception

    at.selectbox(key="selected_model").select("線性迴歸 (Linear Regression)").run()
    assert not at.exception

    at.button(key="train_button").click().run()
    assert not at.exception
    assert any("線性迴歸" in cap.value for cap in at.caption)


def test_sales_app_compare_models_and_predict_slider() -> None:
    """驗證模型比較表按鈕與即時預測滑桿交互作用正常。"""
    at = AppTest.from_file("../sales_app.py", default_timeout=45).run()
    assert not at.exception

    # 測試調整預測滑桿後預估銷售額隨之提高
    before_pred = next(m.value for m in at.metric if m.label == "預估銷售額")
    at.slider(key="pred_num_電視廣告").set_value(95.0).run()
    assert not at.exception
    after_pred = next(m.value for m in at.metric if m.label == "預估銷售額")
    assert float(after_pred.replace(",", "")) > float(before_pred.replace(",", ""))

    # 測試點擊模型比較按鈕
    at.button(key="compare_button").click().run()
    assert not at.exception
