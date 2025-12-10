VERSION = "1.5.0"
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

        payload = {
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

        return payload


# --------------------------
# STREAMLIT SETUP
# --------------------------
st.set_page_config(page_title="Dynamic Efficiency Meter", layout="wide")

# Initialize session state
if "device" not in st.session_state:
    st.session_state.device = SimulatedDevice()

if "df" not in st.session_state:
    st.session_state.df = pd.DataFrame(columns=["ts", "voltage", "current", "power", "pf", "energy_wh", "efficiency", "temp_c"])

if "running" not in st.session_state:
    st.session_state.running = False

if "interval" not in st.session_state:
    st.session_state.interval = 1  # seconds

# --------------------------
# SIDEBAR CONTROLS
# --------------------------
st.sidebar.title("Controls")
mode = st.sidebar.selectbox("Device Mode", ["NORMAL", "PEAK_TEST", "DIAGNOSTIC"])
st.session_state.device.mode = mode

start = st.sidebar.button("Start Simulation")
stop = st.sidebar.button("Stop Simulation")

st.sidebar.markdown("Update interval (seconds)")
st.session_state.interval = st.sidebar.slider("", 0.5, 5.0, 1.0, 0.1)

# Start/stop logic
if start:
    st.session_state.running = True
if stop:
    st.session_state.running = False

# --------------------------
# DASHBOARD PLACEHOLDERS
# --------------------------
st.title("Dynamic Efficiency Meter")
gauge_placeholder = st.empty()
last_sample_placeholder = st.empty()
chart_col1, chart_col2 = st.columns(2)
event_placeholder = st.empty()

# --------------------------
# MAIN SIMULATION LOOP
# --------------------------
while st.session_state.running:
    payload = st.session_state.device.sample()
    row = payload["readings"]
    row["ts"] = payload["ts"]

    # Append to dataframe
    st.session_state.df.loc[len(st.session_state.df)] = row

    # Update gauge
    power_fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=row["power"],
        title={"text": "Power (W)"},
        gauge={"axis": {"range": [0, 5000]}}
    ))
    gauge_placeholder.plotly_chart(power_fig, use_container_width=True)

    # Update last sample time
    last_sample_placeholder.metric("Last sample time", payload["ts"])

    # Update charts
    with chart_col1:
        st.line_chart(st.session_state.df.set_index("ts")[["voltage", "current"]])
    with chart_col2:
        st.line_chart(st.session_state.df.set_index("ts")[["power", "efficiency"]])

    # Show events dynamically
    if payload["events"]:
        event_text = "\n".join([f"{ev['type']} | {ev['param']}={ev['value']}" for ev in payload["events"]])
        event_placeholder.info(event_text)
    else:
        event_placeholder.info("No events")

    # wait interval
    time.sleep(st.session_state.interval)

# --------------------------
# STOPPED MESSAGE
# --------------------------
if not st.session_state.running:
    st.info("Simulation stopped.")
