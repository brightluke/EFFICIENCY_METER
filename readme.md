# BMK24 Streamlit Efficiency Meter


## Install
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt


## Run
streamlit run streamlit_app.py


Open the displayed URL (usually http://localhost:8501)


## Notes
- The UI runs a blocking loop while simulation is "Start". This is intentional for a demo environment.
- To integrate real hardware later, use the MQTT or HTTP hooks described below.