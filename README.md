# ELI2300 – Two-stage RC ladder (Group 11)

Supporting files for the final project report in ELI2300 Dynamical Systems, OsloMet, autumn 2026.
The report (single PDF) is the main submission; this repository contains the source files behind it.
Group members are identified by candidate number: 892 (Part 1, modelling), 721 (Part 2, LTspice),
700 (Part 3, control) and 900 (Part 4, measurements).

## Repository structure

| Folder | Part | Content |
|---|---|---|
| `part2_ltspice/` | 2 – LTspice simulation (721) | LTspice schematics, SPICE output logs, exported waveforms |
| `part2_figures/` | 2 – LTspice simulation (721) | LTspice figures |
| `part3_control/` | 3 – Feedback control (700) | MATLAB script |
| `part4_measurements/` | 4 – Measurements (900) | oscilloscope data, Python analysis, results, figures, photos |

Part 1 (mathematical model) has no separate files: the derivation is in Section 3 and Appendix B of the report.

## Part 2 – LTspice simulation (`part2_ltspice/`, `part2_figures/`)
Software: LTspice 26.1.1 for Windows. Open a file in LTspice and press Run.

| File | Model | Used for |
|---|---|---|
| `RC_ladder_loaded.asc` | ideal (nominal parts) | Tests 1A (step) and 2A (Bode) |
| `test3a.asc` | ideal, same circuit | Tests 3A (PWM 25/50/75 %) and 4 (convergence) |
| `sim_benk.asc` | bench-matched (measured parts, Rgen, probe) | Tests 1B, 3B, the Rgen sweep and 2B |
| `RC_ladder_buffered.asc` | preliminary (10 kΩ, 10 µF) | Preliminary loaded vs. buffered study, 24.11 |

- `logs/` – SPICE output logs (Ctrl+L) for every test, as shown in Appendix C.1 of the report
- `data/` – exported waveforms: Bode data of Test 2A and PWM data of Test 3A (25 %)
- `part2_figures/` – all LTspice figures used in Section 4

Source settings, analysis directives and `.meas` lines for each test are listed in the report (table "LTspice tests") and in the netlists in Appendix C.2.

## Part 3 – Feedback control (`part3_control/`)
MATLAB script `part3_controller.m`: PI and PD control of the ladder, step response, poles, performance, control voltage and noise sensitivity (Control System Toolbox).

## Part 4 – Measurements (`part4_measurements/`)
Bench tests of the single stage, the two-stage ladder and the lightly loaded ladders R10 and R100
(step, sine and 10 kHz PWM), recorded on 25.11.2026 with a Tektronix MSO22 oscilloscope and a
Tektronix AFG1022 function generator. Analysis in Python 3 (NumPy, SciPy, Matplotlib).

| Folder | Content |
|---|---|
| `data/` | 74 oscilloscope recordings (CSV) and 73 scope screenshots in `B_single/`, `L_ladder/`, `R10/` and `R100/`; measured component values in `components.csv` |
| `python/` | analysis scripts: `part4_tools.py`, `test1_step.py`, `test2_bode.py`, `test3_pwm.py` |
| `results/` | result tables written by the scripts |
| `figures/` | figures written by the scripts, and the LTspice schematic of the tested circuits (all used in Section 5) |
| `photos/` | photos of the components, probe compensation, breadboard circuits and bench set-up |

See `part4_measurements/README.md` for the file names and how to run the scripts.
