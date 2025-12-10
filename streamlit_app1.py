VERSION = "1.0.0"
import streamlit as st
import time
import plotly.graph_objects as go
import pandas as pd

st.set_page_config(page_title="Efficiency Meter", layout="wide")

# -------------------------------------------------
# INITIALIZE SESSION STATE
# -------------------------------------------------
if "df" not in st.session_state:
    st.session_state.df = pd.DataFrame(columns=["ts", "voltage", "current", "power", "efficiency"])

if "sim" not in st.session_state:
    st.session_state.sim = type("Sim", (), {"device_id": "ESP32-001"})()

fake_wifi = True
fake_serial = True
run_interval = 1.0  # seconds


# -------------------------------------------------
# SIMULATED SAMPLE (You can replace with real logic)
# -------------------------------------------------
# last row simulated for UI
row = {
    "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
    "voltage": 230,
    "current": 5,
    "power": 1150,
    "efficiency": 92,
}

# push row into session df
st.session_state.df.loc[len(st.session_state.df)] = row

sample = {"events": ["Voltage spike detected"]}


# -------------------------------------------------
# POWER GAUGE
# -------------------------------------------------
power_fig = go.Figure(go.Indicator(
    mode="gauge+number",
    value=row["power"],
    title={"text": "Power (W)"},
    gauge={"axis": {"range": [0, 5000]}}
))

st.subheader("Power Gauge")
st.plotly_chart(power_fig, use_container_width=True)


# -------------------------------------------------
# LAST SAMPLE TIME
# -------------------------------------------------
st.metric("Last sample time", str(row["ts"]))


# -------------------------------------------------
# CHARTS
# -------------------------------------------------
chart_cols = st.columns(2)

with chart_cols[0]:
    st.subheader("Voltage & Current")
    st.line_chart(st.session_state.df.set_index("ts")[["voltage", "current"]])

with chart_cols[1]:
    st.subheader("Power & Efficiency")
    st.line_chart(st.session_state.df.set_index("ts")[["power", "efficiency"]])


# -------------------------------------------------
# EVENTS
# -------------------------------------------------
if sample.get("events"):
    for ev in sample["events"]:
        st.warning(f"Event: {ev}")


# -------------------------------------------------
# SIMULATED COMMUNICATION LOG
# -------------------------------------------------
if fake_wifi:
    st.info(f"[WiFi] POST -> /ingest | ts={row['ts']}")

if fake_serial:
    st.info(f"[Serial] {st.session_state.sim.device_id}: {row}")


# -------------------------------------------------
# SIMULATION LOOP MESSAGE
# -------------------------------------------------
st.info("Simulation stopped. Press Start Simulation to run live UI updates.")


# -------------------------------------------------
# STATIC SNAPSHOT WHEN STOPPED
# -------------------------------------------------
if not st.session_state.df.empty:
    snap_cols = st.columns(2)

    with snap_cols[0]:
        st.subheader("Snapshot: Voltage & Current")
        st.line_chart(st.session_state.df.set_index("ts")[["voltage", "current"]])

    with snap_cols[1]:
        st.subheader("Snapshot: Power & Efficiency")
        st.line_chart(st.session_state.df.set_index("ts")[["power", "efficiency"]])


# ------------------------
# FOOTER
# ------------------------
st.markdown("---")
st.caption("This UI simulates device behavior locally. To connect real hardware later, see README (MQTT/HTTP section).")
