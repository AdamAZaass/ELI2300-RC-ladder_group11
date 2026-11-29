# Part 4 – Measurements

Bench tests of the RC circuits (candidate 900): oscilloscope recordings, the Python analysis,
its result tables and figures, and photos of the set-up. The results are discussed in Section 5
of the report, and the files are listed in Appendix D.

| Folder | Content |
|---|---|
| `data/` | oscilloscope recordings (CSV) and scope screenshots (PNG), measured component values |
| `python/` | analysis scripts |
| `results/` | result tables written by the scripts |
| `figures/` | figures written by the scripts, and the LTspice schematic of the tested circuits |
| `photos/` | photos of the components, probe compensation, breadboard circuits and bench set-up |

## Data (`data/`)
Recorded on 25.11.2026 with a Tektronix MSO22 oscilloscope (two TPP0200 10X probes) and a
Tektronix AFG1022 function generator. CH1 = vin at the circuit input, CH2 = the node under test.
Each recording is a `.csv` file (columns `TIME,CH1,CH2` after the header lines) with a `.png`
screenshot of the scope. Full recording details and notes are in `data/README.md`.

| Folder | Circuit | Recordings |
|---|---|---|
| `B_single/` | single stage R1C1 | B1 step, B2 sine 10 Hz–100 kHz (15 points), B3 PWM 25/50/75 % |
| `L_ladder/` | two-stage ladder, R2 = 1 kΩ, C2 = 100 nF | L1 step (out, mid, repeat), L2 sine 10 Hz–20 kHz (13 points), L3 PWM |
| `R10/` | ladder with R4 = 10 kΩ, C4 = 10 nF in stage 2 | step (out, mid), sine (13 points), PWM |
| `R100/` | ladder with R5 = 100 kΩ, C5 = 1 nF in stage 2 | step (out, mid), sine (13 points), PWM |

`components.csv` holds the nominal and measured (multimeter) values of R1–R5 and C1–C5.

File names: `step` = 0–5 V square wave at 100 Hz, `f<frequency>` = 5 Vpp sine at that frequency
(for example `f1590` = 1590 Hz, `f10k` = 10 kHz), `pwm_D<duty>` = 0–5 V pulse at 10 kHz with that
duty cycle in percent. `_out` = CH2 on the output second_out, `_mid` = CH2 on the intermediate
node ladder_mid.

## Analysis scripts (`python/`)
Python 3 with NumPy, SciPy and Matplotlib.

| Script | Test | Writes |
|---|---|---|
| `test1_step.py` | step response: rise time (10–90 %), time to 63.2 %, 2 % settling time | `figures/fig_step_single_ladder.png`, `fig_step_loading.png`, `fig_step_details.png`; `results/step_results.csv` |
| `test2_bode.py` | sine: gain, phase and −3 dB frequency | `figures/fig_bode.png`, `fig_corner_frequency.png`; `results/bode_results.csv`, `bode_summary.csv` |
| `test3_pwm.py` | PWM: mean output and ripple | `figures/fig_pwm_waveforms.png`, `fig_pwm_results.png`; `results/pwm_results.csv` |
| `part4_tools.py` | shared by the three scripts: folders, measured component values, circuit model, file reading, plot style | – |

Run the scripts from the `part4_measurements` folder in this order (`test3_pwm.py` reads
`results/step_results.csv`):

```
python python/test1_step.py
python python/test2_bode.py
python python/test3_pwm.py
```

The scripts find `data/`, `results/` and `figures/` from their own location, so keep the folder
layout unchanged.

## Figures (`figures/`)
The seven `fig_*.png` files listed above are written by the scripts. `fig_circuit_ltspice.png`
(the four tested circuits with the measured component values) is an LTspice schematic and is not
produced by the scripts.

## Photos (`photos/`)

| File | Content |
|---|---|
| `01_components_measured.png` | components with measured values |
| `02_probe_compensation_before.png`, `03_probe_compensation_after.png` | probe compensation before and after adjustment |
| `04_setup_afg_board.png` | function generator connected to the breadboard |
| `05_board_single_stage.png` | single stage on the breadboard, with probes |
| `06_board_ladder_top.png`, `07_board_ladder_probes.png` | two-stage ladder, top view and with probes connected |
| `08_board_R10.png` | R10 ladder on the breadboard |
| `09_bench_setup_step_test.jpg` | generator, oscilloscope and breadboard during the step test |
