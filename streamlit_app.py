version = "3.0.0"
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import time
import random

# --------------------------
# SIMULATED DEVICE CLASS
# --------------------------
class SimulatedDevice:
    def __init__(self, device_id="ESP32-001", fw_ver="1.0", mode="NORMAL"):
        self.device_id = device_id
        self.fw_ver = fw_ver
        self.mode = mode
        self.v_base = 230.0
        self.i_base = 5.0
        self.energy_wh = 0.0

    def _iso_now(self):
        return time.strftime("%Y-%m-%d %H:%M:%S")

    def _compute_efficiency(self, power, voltage, current):
        ideal = voltage * current
        if ideal <= 0:
            return 0.0
        eff = power / ideal
        return max(0.0, min(1.0, eff))

    def sample(self):
        noise_v = random.gauss(0, 0.5)
        noise_i = random.gauss(0, 0.08)
        v = self.v_base + noise_v
        i = max(0.0, self.i_base + noise_i)
        pf = round(random.uniform(0.9, 0.99), 3)

        events = []
        if self.mode == 'PEAK_TEST' and random.random() < 0.15:
            v += random.uniform(10, 40)
            events.append({"type": "peak_test_spike", "param": "voltage", "value": v})
        if self.mode == 'DIAGNOSTIC' and random.random() < 0.1:
            pf = round(random.uniform(0.6, 0.85), 3)
            events.append({"type": "diagnostic_low_pf", "param": "pf", "value": pf})

        power = v * i * pf
        self.energy_wh += power / 3600.0
        temp_c = round(25 + (i * 0.6) + random.gauss(0, 0.5), 2)

        return {
            'device_id': self.device_id,
            'firmware_version': self.fw_ver,
            'ts': self._iso_now(),
            'readings': {
                'voltage': round(v, 3),
                'current': round(i, 3),
                'power': round(power, 3),
                'pf': pf,
                'energy_wh': round(self.energy_wh, 3),
                'efficiency': round(self._compute_efficiency(power, v, i), 3),
                'temp_c': temp_c
            },
            'events': events,
            'meta': {'mode': self.mode}
        }

# --------------------------
# STREAMLIT SETUP
# --------------------------
st.set_page_config(page_title="Efficiency Meter V3", layout="wide", initial_sidebar_state="expanded")

# --------------------------
# SESSION STATE INIT
# --------------------------
if "device" not in st.session_state:
    st.session_state.device = SimulatedDevice()
if "df" not in st.session_state:
    st.session_state.df = pd.DataFrame(columns=["ts", "voltage", "current", "power", "pf", "energy_wh", "efficiency", "temp_c"])
if "events" not in st.session_state:
    st.session_state.events = pd.DataFrame(columns=["ts", "type", "param", "value"])
if "running" not in st.session_state:
    st.session_state.running = False
if "interval" not in st.session_state:
    st.session_state.interval = 1.0

# --------------------------
# SIDEBAR CONTROLS
# --------------------------
st.sidebar.title("Controls")
mode = st.sidebar.selectbox("Device Mode", ["NORMAL", "PEAK_TEST", "DIAGNOSTIC"])
st.session_state.device.mode = mode
start = st.sidebar.button("Start Simulation")
stop = st.sidebar.button("Stop Simulation")
st.session_state.interval = st.sidebar.slider("Update interval (seconds)", 0.5, 5.0, 1.0, 0.1)

if start:
    st.session_state.running = True
if stop:
    st.session_state.running = False

# --------------------------
# DASHBOARD PLACEHOLDERS
# --------------------------
st.title("Efficiency Meter V3")
col1, col2, col3 = st.columns(3)
gauge_power_placeholder = col1.empty()
gauge_temp_placeholder = col2.empty()
last_sample_placeholder = col3.empty()
chart_col1, chart_col2 = st.columns(2)
events_table_placeholder = st.empty()

# --------------------------
# MAIN SIMULATION LOOP
# --------------------------
while st.session_state.running:
    payload = st.session_state.device.sample()
    row = payload["readings"]
    row["ts"] = payload["ts"]
    st.session_state.df.loc[len(st.session_state.df)] = row

    # --------------------------
    # POWER GAUGE
    # --------------------------
    power_fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=row["power"],
        title={"text": "Power (W)"},
        gauge={"axis": {"range": [0, 5000]}, "bar": {"color": "green"}}
    ))
    gauge_power_placeholder.plotly_chart(power_fig, use_container_width=True)

    # --------------------------
    # TEMPERATURE GAUGE
    # --------------------------
    temp_fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=row["temp_c"],
        title={"text": "Temperature (°C)"},
        gauge={"axis": {"range": [0, 100]}, "bar": {"color": "red"}}
    ))
    gauge_temp_placeholder.plotly_chart(temp_fig, use_container_width=True)

    # --------------------------
    # LAST SAMPLE TIME
    # --------------------------
    last_sample_placeholder.metric("Last Sample Time", payload["ts"])

    # --------------------------
    # CHARTS
    # --------------------------
    if not st.session_state.df.empty:
        df_chart = st.session_state.df.set_index("ts")
        if all(col in df_chart.columns for col in ["voltage", "current"]):
            with chart_col1:
                st.line_chart(df_chart[["voltage", "current"]])
        if all(col in df_chart.columns for col in ["power", "efficiency", "temp_c"]):
            with chart_col2:
                st.line_chart(df_chart[["power", "efficiency", "temp_c"]])

    # --------------------------
    # EVENTS TABLE (latest 5 with vectorized alerts)
    # --------------------------
    for ev in payload["events"]:
        st.session_state.events.loc[len(st.session_state.events)] = {
            "ts": payload["ts"],
            "type": ev["type"],
            "param": ev["param"],
            "value": round(ev["value"], 3)
        }

    latest_events = st.session_state.events.tail(5).reset_index(drop=True)

    if not latest_events.empty:
        # Vectorized alert assignment
        latest_events["alert"] = (
            latest_events["type"]
            .str.contains("spike").map({True: "🔴", False: ""})
        )
        mask = latest_events["alert"] == ""
        latest_events.loc[mask, "alert"] = latest_events.loc[mask, "type"].str.contains("low_pf").map({True: "🟠", False: "🟢"})

        events_table_placeholder.table(latest_events[["alert", "ts", "type", "param", "value"]])

    # --------------------------
    time.sleep(st.session_state.interval)

# --------------------------
# STOPPED MESSAGE
# --------------------------
if not st.session_state.running:
    st.info("Simulation stopped.")
