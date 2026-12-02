"""房產 Streamlit 專案的邏輯單元測試與 AppTest 介面驗證。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP_DIR))

from charts import (  # noqa: E402
    build_correlation_bar_chart,
    build_district_comparison_chart,
    build_numeric_feature_chart,
)
from data_utils import (  # noqa: E402
    FEATURE_COLUMNS,
    LABEL_COLUMN,
    compute_feature_correlations,
    compute_pearson_r,
    filter_dataframe,
    load_raw_data,
    sanitize_dataframe,
    split_features_labels,
    summarize_categorical_feature,
)


class DataUtilsTest(unittest.TestCase):
    """驗證資料讀取、X/y 拆解與統計計算。"""

    def test_load_and_split(self) -> None:
        df = load_raw_data()
        self.assertEqual(len(df), 10)
        X, y = split_features_labels(df)
        self.assertEqual(X.shape, (10, 4))
        self.assertEqual(list(X.columns), FEATURE_COLUMNS)
        self.assertEqual(y.name, LABEL_COLUMN)
        self.assertEqual(y.shape, (10,))

    def test_correlations_and_charts(self) -> None:
        df = load_raw_data()
        corr_df = compute_feature_correlations(df)
        self.assertEqual(len(corr_df), 3)
        r_area = compute_pearson_r(df, "建築坪數")
        self.assertIsNotNone(r_area)
        self.assertGreater(r_area, 0.7)

        summary = summarize_categorical_feature(df)
        self.assertEqual(set(summary["行政區域"]), {"大安區", "信義區", "板橋區"})

        # 確認圖表建置不報錯並能序列化為 Vega-Lite dict
        for feat in FEATURE_COLUMNS:
            if feat == "行政區域":
                spec = build_district_comparison_chart(df).to_dict()
            else:
                spec = build_numeric_feature_chart(df, feat).to_dict()
            self.assertIn("layer", spec)
        corr_spec = build_correlation_bar_chart(corr_df).to_dict()
        self.assertIn("layer", corr_spec)

    def test_sanitize_drops_incomplete_rows(self) -> None:
        import pandas as pd

        df = load_raw_data()
        extra = pd.DataFrame([{"建築坪數": None, "屋齡_年": 5, "行政區域": "大安區", "捷運距離_公尺": 200, "房屋總價_萬元": 1500}])
        incomplete = pd.concat([df, extra], ignore_index=True)
        cleaned = sanitize_dataframe(incomplete)
        self.assertEqual(len(cleaned), 10)

    def test_filter_empty(self) -> None:
        df = load_raw_data()
        empty = filter_dataframe(
            df,
            districts=[],
            area_range=(10.0, 60.0),
            age_range=(0.0, 30.0),
            mrt_range=(0.0, 1000.0),
        )
        self.assertTrue(empty.empty)


class StreamlitAppTest(unittest.TestCase):
    """驗證 Streamlit 應用程式首頁渲染與互動元件。"""

    def test_app_initial_render_and_interactions(self) -> None:
        app_path = str(APP_DIR / "streamlit_app.py")
        at = AppTest.from_file(app_path, default_timeout=10).run()
        self.assertFalse(at.exception, f"初始執行發生例外: {at.exception}")

        # 檢查標題與四個 KPI 指標
        self.assertTrue(any("房產資料集" in t.value for t in at.title))
        self.assertGreaterEqual(len(at.metric), 4)
        self.assertEqual(at.metric[0].value, "10 筆")

        # 切換深度比較特徵為「行政區域」
        at.segmented_control(key="deep_feature_selector").set_value("行政區域").run()
        self.assertFalse(at.exception, f"切換行政區域發生例外: {at.exception}")

        # 關閉分色與趨勢線
        at.toggle(key="color_by_district").set_value(False).run()
        at.toggle(key="show_trendline").set_value(False).run()
        self.assertFalse(at.exception)

        # 篩選單一行政區域
        at.pills(key="district_filter").set_value(["大安區"]).run()
        self.assertFalse(at.exception)
        self.assertEqual(at.metric[0].value, "4 筆")

        # 清空行政區域篩選，確認空狀態友善提示而不崩潰
        at.pills(key="district_filter").set_value([]).run()
        self.assertFalse(at.exception)
        self.assertGreaterEqual(len(at.warning), 1)

        # 點擊重設按鈕恢復 10 筆
        reset_btn = [b for b in at.button if "重設" in b.label][0]
        reset_btn.click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.metric[0].value, "10 筆")


if __name__ == "__main__":
    unittest.main(verbosity=2)
