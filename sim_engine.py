import random
import time

class SimulatedDevice:
    def __init__(self, device_id="ESP32-001", fw_ver="1.0", mode="NORMAL"):
        self.device_id = device_id
        self.fw_ver = fw_ver
        self.mode = mode
        self.v_base = 230.0
        self.i_base = 5.0
        self.energy_wh = 0.0

    def _iso_now(self):
        return time.strftime("%Y-%m-%dT%H:%M:%S")

    def _compute_efficiency(self, power, voltage, current):
        # placeholder efficiency formula: f(power/load), keep between 0..1.0
        ideal = voltage * current
        if ideal <= 0:
            return 0.0
        eff = power / ideal
        # clamp
        eff = max(0.0, min(1.0, eff))
        return eff

    def sample(self):
        # add random noise
        noise_v = random.gauss(0, 0.5)
        noise_i = random.gauss(0, 0.08)

        # mode effects
        v = self.v_base + noise_v
        i = max(0.0, self.i_base + noise_i)
        pf = round(random.uniform(0.9, 0.99), 3)

        # mode-specific anomalies
        events = []
        if self.mode == 'PEAK_TEST' and random.random() < 0.15:
            v += random.uniform(10, 40)
            events.append({"type": "peak_test_spike", "param": "voltage", "value": v})

        if self.mode == 'DIAGNOSTIC' and random.random() < 0.1:
            pf = round(random.uniform(0.6, 0.85), 3)
            events.append({"type": "diagnostic_low_pf", "param": "pf", "value": pf})

        power = v * i * pf
        # energy accumulation: assume delta t ~ 1 sec for roughness
        self.energy_wh += power / 3600.0

        # temperature sim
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

    def inject_spike(self):
        # cause next sample to have an obvious high voltage
        self.v_base += 40

    def inject_low_pf(self):
        # temporarily reduce pf by increasing noisiness (handled on sampling)
        self.v_base -= 0.5
        self.i_base += 0.2
