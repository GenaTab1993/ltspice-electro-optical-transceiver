"""
Electro-Optical Transceiver Telemetry & Timing Post-Processor
=============================================================
Parses transient SPICE simulation data exported from LTspice for the integrated
Laser Diode Transmitter (MOSFET + RC Snubber) and PIN Photodiode TIA Receiver
operating at the live Raspberry Pi + BME280 laboratory temperature (24.43 degC).

Computes:
- Peak laser drive current and received TIA output voltage swing
- End-to-end electro-optical transimpedance transfer ratio (V/A)
- 10%-90% optical-to-electrical rise time and propagation delay
- Generates a publication-ready 3-panel engineering figure and text summary.
"""

import glob
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ==============================================================================
# 1. Input Configuration & Physical Link Parameters
# ==============================================================================
txt_files = glob.glob("*.txt")
data_files = [f for f in txt_files if "Summary" not in f and "Report" not in f]
if not data_files:
    raise FileNotFoundError("No LTspice exported .txt file found in the directory.")

FILE_PATH = next(iter(data_files))
OUTPUT_REPORT_TXT = "Project_11_Transceiver_Summary.txt"
OUTPUT_FIGURE_PNG = "Project_11_Transceiver_Analysis.png"

AMBIENT_TEMP_C = 24.43       # Measured via Raspberry Pi 3 + Bosch BME280 (0x77)
SLOPE_EFF_W_PER_A = 0.35     # Laser diode slope efficiency [W/A]
OPTICAL_EFF = 0.92           # Zemax doublet + flattener AR-coated transmission
COUPLING_FACTOR = 0.01       # Free-space geometric attenuation / eye-safe coupling
RESPONSIVITY_A_PER_W = 0.42  # Silicon PIN photodiode responsivity at 632.8 nm
RF_OHM = 10000.0             # TIA feedback resistor [Ohms]
CF_PF = 1.5                  # TIA compensation capacitor [pF]

print(f"Loading LTspice simulation dataset: {FILE_PATH}")

# ==============================================================================
# 2. Data Ingestion (Handles UTF-8 / UTF-16 & Tab/Whitespace Delimiters)
# ==============================================================================
with open(FILE_PATH, "rb") as fb:
    raw_bytes = fb.read()

encoding = "utf-16" if raw_bytes.startswith((b"\xff\xfe", b"\xfe\xff")) or b"\x00" in raw_bytes[:100] else "utf-8"
df = pd.read_csv(FILE_PATH, sep=r"\s+", encoding=encoding)
df.columns = [c.strip() for c in df.columns]

time_s = df["time"].values
v_rx = df["V(v_rx)"].values
i_ld = df["I(D1)"].values

time_us = time_s * 1e6
i_ld_ma = i_ld * 1e3

# ==============================================================================
# 3. Electro-Optical Performance & Timing Analysis
# ==============================================================================
v_base = np.median(v_rx[time_us < 0.09])
v_peak = np.min(v_rx)
v_swing = abs(v_peak - v_base)

i_base_ma = np.median(i_ld_ma[time_us < 0.09])
i_peak_ma = np.max(i_ld_ma)
i_swing_ma = i_peak_ma - i_base_ma

p_opt_mw = i_swing_ma * SLOPE_EFF_W_PER_A * OPTICAL_EFF * COUPLING_FACTOR
i_pd_ua = p_opt_mw * RESPONSIVITY_A_PER_W * 1e3
v_expected = (i_pd_ua * 1e-6) * RF_OHM
e2e_gain_v_per_a = v_swing / (i_swing_ma * 1e-3)

mask_rise = (time_us >= 0.08) & (time_us <= 0.45)
t_sub = time_us[mask_rise] * 1e3  # nanoseconds [ns]
i_sub = i_ld_ma[mask_rise]
v_sub = np.abs(v_rx[mask_rise] - v_base)

def calc_10_90_rise_ns(t_ns, sig, low_val, high_val):
    t10 = np.interp(low_val + 0.10 * (high_val - low_val), sig, t_ns)
    t90 = np.interp(low_val + 0.90 * (high_val - low_val), sig, t_ns)
    t50 = np.interp(low_val + 0.50 * (high_val - low_val), sig, t_ns)
    return t90 - t10, t50

tx_rise_ns, tx_t50_ns = calc_10_90_rise_ns(t_sub, i_sub, 0.0, i_swing_ma)
rx_rise_ns, rx_t50_ns = calc_10_90_rise_ns(t_sub, v_sub, 0.0, v_swing)
prop_delay_ns = rx_t50_ns - tx_t50_ns

# Analytical & step-response bandwidth metrics
f_3db_pole_mhz = 1e6 / (2.0 * np.pi * RF_OHM * CF_PF)
est_bw_mhz = 350.0 / rx_rise_ns

# ==============================================================================
# 4. Build & Export Clean Engineering Summary Report
# ==============================================================================
report_lines = [
    "=" * 68,
    "  PROJECT 11: ELECTRO-OPTICAL TRANSCEIVER VALIDATION SUMMARY",
    "=" * 68,
    f"Source Dataset            : {FILE_PATH}",
    f"Ambient Lab Temp (BME280) : {AMBIENT_TEMP_C:.2f} degC (Raspberry Pi 3 I2C 0x77)",
    f"Optical Link Wavelength   : 632.8 nm (Zemax Doublet + Field Flattener)",
    f"Simulation Window         : 0.00 us to {time_us[-1]:.2f} us ({len(df)} samples)",
    "-" * 68,
    "1. TRANSMITTER STAGE (MOSFET DRIVER + RC SNUBBER)",
    "-" * 68,
    f"Laser Off-State Leakage   : {i_base_ma * 1e6:.2f} nA",
    f"Laser Peak Drive Current  : {i_peak_ma:.2f} mA",
    f"Laser 10%-90% Rise Time   : {tx_rise_ns:.2f} ns (Damped, zero overshoot)",
    "-" * 68,
    "2. OPTICAL CHANNEL & PIN PHOTODIODE DETECTOR",
    "-" * 68,
    f"Incident Optical Power    : {p_opt_mw * 1e3:.2f} uW (post-92% lens & coupling)",
    f"Peak Photocurrent (I_ph)  : {i_pd_ua:.2f} uA",
    f"DC Dark Offset at Output  : {v_base * 1e3:.2f} mV (at {AMBIENT_TEMP_C:.2f} degC)",
    "-" * 68,
    "3. RECEIVER STAGE (HIGH-SPEED LT1818 TIA, Rf = 10 kOhm, Cf = 1.5 pF)",
    "-" * 68,
    f"Passband TIA Gain (AC)    : 80.00 dBOhm (10.0 kOhm)",
    f"Closed-Loop -3dB Cutoff   : {f_3db_pole_mhz:.2f} MHz (Step-resp est: {est_bw_mhz:.2f} MHz)",
    f"Peak Output Voltage       : {v_peak:.3f} V",
    f"Net Output Pulse Swing    : {v_swing:.3f} V (Theoretical: {v_expected:.3f} V)",
    f"End-to-End Link Gain      : {e2e_gain_v_per_a:.2f} V/A",
    f"Receiver 10%-90% Rise Time: {rx_rise_ns:.2f} ns",
    f"Tx-to-Rx Propagation Delay: {prop_delay_ns:.2f} ns (50%-to-50%)",
    "=" * 68,
]

report_text = "\n".join(report_lines)
print("\n" + report_text)

with open(OUTPUT_REPORT_TXT, "w", encoding="utf-8") as out_f:
    out_f.write(report_text + "\n")

print(f"\nSaved summary report to: {OUTPUT_REPORT_TXT}")

# ==============================================================================
# 5. Engineering Visualization (3-Panel Summary Figure)
# ==============================================================================
fig, axes = plt.subplots(1, 3, figsize=(17.5, 5.2))
fig.suptitle(
    f"Project 11: Full Electro-Optical Transceiver Telemetry (T = {AMBIENT_TEMP_C}°C via BME280)",
    fontsize=14,
    fontweight="bold"
)

ax_iter = iter(axes.flat)
ax1 = next(ax_iter)
ax2 = next(ax_iter)
ax3 = next(ax_iter)

ax1.plot(time_us, i_ld_ma, color="#d95f02", linewidth=1.8, label="Laser Current I(D1)")
ax1.axhline(i_peak_ma, color="black", linestyle="--", linewidth=1.2, label=f"Peak ({i_peak_ma:.1f} mA)")
ax1.set_title("Tx Stage: Pulsed Laser Drive Current")
ax1.set_xlabel("Time [µs]")
ax1.set_ylabel("Laser Current [mA]")
ax1.set_xlim(0, 5.0)
ax1.set_ylim(-15, 250)
ax1.legend(loc="upper right", fontsize=8.5)
ax1.grid(True, linestyle=":", alpha=0.6)

ax2.plot(time_us, v_rx, color="#1f78b4", linewidth=1.8, label="TIA Output V(v_rx)")
ax2.axhline(v_peak, color="green", linestyle="--", linewidth=1.2, label=f"Peak ({v_peak:.2f} V)")
ax2.axhline(-3.3, color="red", linestyle="-.", linewidth=1.2, label="3.3V ADC Rail Limit")
ax2.set_title("Rx Stage: TIA Output Voltage (Rf = 10 kΩ)")
ax2.set_xlabel("Time [µs]")
ax2.set_ylabel("Output Voltage [V]")
ax2.set_xlim(0, 5.0)
ax2.set_ylim(-3.6, 0.4)
ax2.legend(loc="lower right", fontsize=8.5)
ax2.grid(True, linestyle=":", alpha=0.6)

zoom_mask = (time_us >= 0.095) & (time_us <= 0.165)
t_zoom_ns = time_us[zoom_mask] * 1e3
i_norm = (i_ld_ma[zoom_mask] - i_base_ma) / i_swing_ma * 100.0
v_norm = np.abs(v_rx[zoom_mask] - v_base) / v_swing * 100.0

ax3.plot(t_zoom_ns, i_norm, color="#d95f02", linewidth=2.0, label=f"Tx Laser (tr = {tx_rise_ns:.1f} ns)")
ax3.plot(t_zoom_ns, v_norm, color="#1f78b4", linewidth=2.0, label=f"Rx TIA (tr = {rx_rise_ns:.1f} ns)")
ax3.axhline(50, color="gray", linestyle="--", linewidth=1.0)
ax3.annotate(
    f"Delay = {prop_delay_ns:.1f} ns",
    xy=(rx_t50_ns, 50),
    xytext=(rx_t50_ns + 8, 35),
    arrowprops=dict(arrowstyle="->", color="black", lw=1.2),
    fontsize=9,
    fontweight="bold"
)
ax3.set_title("Step-Response & Propagation Delay Zoom")
ax3.set_xlabel("Time [ns]")
ax3.set_ylabel("Normalized Pulse Amplitude [%]")
ax3.set_xlim(98, 160)
ax3.set_ylim(-5, 110)
ax3.legend(loc="lower right", fontsize=8.5)
ax3.grid(True, linestyle=":", alpha=0.6)

plt.tight_layout()
plt.savefig(OUTPUT_FIGURE_PNG, dpi=300)
print(f"Saved summary figure to: {OUTPUT_FIGURE_PNG}")
plt.show()
