# Full Electro-Optical Transceiver: Laser Driver, Zemax Link & TIA Receiver

**Ansys Zemax OpticStudio • LTspice Cosimulation • Raspberry Pi BME280 Telemetry • Python**

![Zemax OpticStudio](https://img.shields.io/badge/Ansys_Zemax-OpticStudio-blue.svg)
![LTspice](https://img.shields.io/badge/LTspice-SPICE_Cosimulation-orange.svg)
![Python](https://img.shields.io/badge/Python-3.8%2B-green.svg)
![Status](https://img.shields.io/badge/Status-Approved-brightgreen.svg)

---

## 1. Project Overview
This project demonstrates an end-to-end **electro-optical transceiver cosimulation** bridging optical ray-tracing, analog circuit design, embedded environmental telemetry, and automated Python signal processing.

Building upon prior system phases, a damped **N-Channel MOSFET pulsed laser transmitter** is coupled through a **632.8 nm AR-coated doublet/flattener optical channel** modeled in **Ansys Zemax OpticStudio** and received by a dual-supply **PIN photodiode transimpedance amplifier (TIA)** in **LTspice**. All optical refractive indices and SPICE thermal dark-current models are anchored to live laboratory conditions (**T = 24.43°C**, **P = 1009.92 hPa / 0.9967 atm**) acquired via a **Raspberry Pi 3B+ and Bosch BME280 (`0x77`)** hardware telemetry node.

---

## 2. Multi-Domain System Architecture

### A. Optical Channel & Detector Coupling (`Ansys Zemax OpticStudio`)
* **Environmental State (`BME280`):** Configured in Zemax System Explorer at T = 24.43°C and P = 0.9967 atm.
* **Detector Encircled Energy:** Geometric Encircled Energy verification across a 400 µm PIN photodiode active radius (0.8 mm diameter) confirms **~100% energy capture** for on-axis (0°) and mid-field (7°) beams, and **~78% collection** at the 14° edge field.

![Zemax Geometric Encircled Energy](images/zemax_detector_coupling.png)
*Figure 1: Ansys Zemax Geometric Encircled Energy at T = 24.43°C and P = 0.9967 atm, verifying detector spot containment across a 400 µm PIN photodiode active radius.*

### B. Electronic Transmitter & TIA Receiver (`LTspice`)
1. **Pulsed Laser Transmitter (`Tx Stage`):**
   * `5.0 V` pulse modulation (`500 kHz`, `500 ns` pulse width, `5 ns` edges) driving a `2N7002` low-side N-Channel MOSFET through `R_gate = 10 Ω`.
   * `9.0 V` rail feeding a `20 nH` parasitic PCB trace inductance, `R_LD = 35 Ω`, and laser diode `D1`, damped by an **RC Snubber (`R_snub = 22 Ω`, `C_snub = 1 nF`)** to eliminate switching overshoot.
2. **Electro-Optical Link & PIN Photodiode (`Behavioral Model`):**
   * Models laser slope efficiency (`0.35 W/A`), Zemax AR-coated transmission (`92%`), geometric link coupling (`0.01`), silicon PIN responsivity at `632.8 nm` (`0.42 A/W`), junction capacitance (`C_j = 5.0 pF`), and temperature-dependent dark current at `.TEMP 24.43`.
3. **High-Speed Transimpedance Receiver (`Rx TIA Stage`):**
   * Dual-supply (`±5.0 V`) **`LT1818`** operational amplifier configured with **`R_f = 10 kΩ`** transimpedance feedback and **`C_f = 1.5 pF`** phase-compensation capacitor to prevent C_j-induced gain peaking.

![LTspice Transceiver Schematic](images/transceiver_schematic.png)
*Figure 2: Integrated LTspice electro-optical transceiver schematic coupling the damped MOSFET laser driver (left), behavioral optical channel at 24.43°C (center), and dual-supply LT1818 TIA receiver (right).*

---

## 3. Experimental & Simulation Results

### A. End-to-End Telemetry & Timing Metrics (`Python Post-Processing`)

| Stage | Parameter | Measured Value | Target / Ideal Reference | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Tx Driver** | Laser Peak Drive Current (`I_D1`) | **`221.72 mA`** | `~220 mA` nominal, zero ringing | **PASS** |
| **Tx Driver** | Laser 10%–90% Rise Time | **`3.64 ns`** | Critically damped (< 10 ns) | **PASS** |
| **Optical Link** | Incident Optical Power at PIN | **`713.95 µW`** | Post-92% Zemax lens & coupling | **PASS** |
| **PIN Detector** | Peak Photocurrent (`I_ph`) | **`299.86 µA`** | `300 µA` nominal at 632.8 nm | **PASS** |
| **PIN Detector** | Thermal Dark Offset (`24.43°C`) | **`-20.00 mV`** | `< 1%` of full-scale output | **PASS** |
| **Rx TIA** | Net Output Pulse Swing (`V_rx`) | **`2.975 V`** | `2.999 V` ideal (< 3.3 V ADC limit) | **PASS** |
| **Rx TIA** | Closed-Loop `-3 dB` Bandwidth | **`10.61 MHz`** | Flat `80.00 dBΩ` passband | **PASS** |
| **System Link** | Tx-to-Rx Propagation Delay (`50%`) | **`11.81 ns`** | `< 20.0 ns` latency budget | **PASS** |
| **System Link** | Receiver 10%–90% Rise Time | **`28.56 ns`** | `< 35.0 ns` pulse edge fidelity | **PASS** |

### B. Frequency-Domain Stability (`AC Bode Analysis`)
![LTspice TIA Bode Plot](images/tia_bode_plot.png)
*Figure 3: Small-signal AC Bode frequency response at the TIA summing node, confirming a flat 80.00 dBΩ (10 kΩ) passband and a damped -3 dB cutoff at 10.61 MHz with zero gain peaking.*

### C. Multi-Pulse Transient & Step-Response Dashboard (`Python`)
![Python Transceiver Telemetry](images/Project_11_Transceiver_Analysis.png)
*Figure 4: Three-panel Python post-processing summary at T = 24.43°C (BME280), illustrating (left) pulsed laser drive current, (center) unsaturated TIA output voltage within the 3.3 V ADC ceiling, and (right) zoomed rising-edge step response showing the 11.8 ns propagation delay.*

---

## 4. Repository Structure & Usage

```text
ltspice-electro-optical-transceiver/
├── Project_11_Optical_Link_Coupling.zmx                          # Zemax optical link model (24.43°C, 0.9967 atm)
├── Project_11_ElectroOptical_Transceiver - No Saturation + Transimpedance Gain.asc # LTspice schematic
├── Project_11_ElectroOptical_Transceiver - No Saturation + Transimpedance Gain.txt # Raw LTspice export
├── analyze_transceiver.py                                        # Automated Python timing & telemetry script
├── Project_11_Transceiver_Summary.txt                            # Generated plain-text engineering report
├── images/
│   ├── zemax_detector_coupling.png                               # Zemax Geometric Encircled Energy plot
│   ├── transceiver_schematic.png                                 # Full LTspice schematic screenshot
│   ├── tia_bode_plot.png                                         # LTspice AC Bode frequency response
│   └── Project_11_Transceiver_Analysis.png                       # High-resolution 3-panel Python dashboard
└── README.md                                                     # Project documentation
```

### Running the Post-Processing Script
```bash
pip install numpy pandas matplotlib
python analyze_transceiver.py
```

---

## 5. Full Electro-Optics Engineering Portfolio
For complete optical design reports, acceptance test procedure (ATP) logs, thermal wavefront analyses, and multi-system validation documentation across additional projects, view the full portfolio:

* **[Engineering Portfolio – Genady Tabachnik (Google Docs)](https://https://google.com)**
