"""Weather x Landscape Correlation Explorer — Streamlit app.

Serves a date slider with 4 synchronized satellite/weather panels and an
NDVI time-series chart.

Run:
    streamlit run app.py
"""

import json
import math
import os

PANELS_DIR = os.path.join(os.path.dirname(__file__), "panels")
INDEX_FILE = os.path.join(PANELS_DIR, "index.json")

PANEL_LABELS = {
    "true_color": "True Color (RGB)",
    "temperature": "Temperature (ERA5 t2m)",
    "precipitation": "Precipitation (ERA5 tp)",
    "ndvi_anomaly": "NDVI Anomaly (Z-score)",
}


def load_index():
    if not os.path.exists(INDEX_FILE):
        return []
    with open(INDEX_FILE) as fh:
        return json.load(fh)


def main():
    try:
        import streamlit as st
    except ImportError:
        raise ImportError("streamlit required: pip install streamlit>=1.28.0")

    st.set_page_config(
        page_title="Weather × Landscape Explorer",
        layout="wide",
        page_icon="🛰",
    )

    st.title("🛰 Weather × Landscape Correlation Explorer")
    st.caption("Paravachasca valley — Sentinel-2 × ERA5-Land")

    index = load_index()

    if not index:
        st.error(
            "No panels found.  Run `python render_panels.py` first to generate panel images."
        )
        return

    # Only show dates with at least true_color available
    available = [e for e in index if e["panels"].get("true_color")]
    if not available:
        st.error("No rendered panels found. Run render_panels.py first.")
        return

    dates = [e["date"] for e in available]
    date_labels = [f"{d[:4]}-{d[4:6]}-{d[6:]}" for d in dates]

    idx = st.slider(
        "Date",
        min_value=0,
        max_value=len(dates) - 1,
        value=len(dates) - 1,
        format="",
    )

    entry = available[idx]
    date_str = entry["date"]
    panel_dir = os.path.join(PANELS_DIR, date_str)
    display_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"

    st.subheader(f"Date: {display_date}")

    # 4 panels
    cols = st.columns(4)
    for col, (key, label) in zip(cols, PANEL_LABELS.items()):
        with col:
            st.caption(label)
            img_path = os.path.join(panel_dir, f"{key}.png")
            if os.path.exists(img_path):
                st.image(img_path, use_column_width=True)
            else:
                st.info("No data")

    # Metrics
    ndvi_val = entry.get("ndvi")
    col1, col2 = st.columns(2)
    col1.metric("Mean NDVI", f"{ndvi_val:.3f}" if ndvi_val is not None else "N/A")

    # Time series chart
    st.divider()
    st.subheader("NDVI Time Series")

    import pandas as pd
    df = pd.DataFrame([
        {
            "date": pd.to_datetime(e["date"], format="%Y%m%d"),
            "ndvi": e.get("ndvi"),
        }
        for e in available
        if e.get("ndvi") is not None
    ])

    if not df.empty:
        df = df.sort_values("date")
        # Highlight selected date
        selected_dt = pd.to_datetime(date_str, format="%Y%m%d")
        df["selected"] = df["date"] == selected_dt

        st.line_chart(df.set_index("date")["ndvi"])


if __name__ == "__main__":
    main()
