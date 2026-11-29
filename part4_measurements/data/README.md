# ELI2300 Part 4 – bench data (25 Nov 2026)

Instruments: Tektronix MSO22 oscilloscope with two TPP0200 10X probes (compensated before use),
Tektronix AFG1022 function generator (Load = High Z, Out1).
Every test has a `.csv` file (scope waveform, 250 000 points for most files and 25 000–200 000 for
some sine recordings, columns `TIME,CH1,CH2` after the header lines) and a `.png` screenshot of the
scope at the same moment (73 screenshots for 74 files).
CH1 = vin at the circuit input. CH2 = the node under test.
Component values: `components.csv` (measured with a multimeter).

| Folder | Circuit | Files |
|---|---|---|
| `B_single` | R1 991 Ω + C1 102.3 nF, CH2 = one_out | B1 step, B2 sine 10 Hz–100 kHz (15 points), B3 PWM 25/50/75 % |
| `L_ladder` | R1C1 + R2 993 Ω / C2 98.39 nF | L1 step (out, mid, repeat), L2 sine 10 Hz–20 kHz (13 points), L3 PWM |
| `R10` | R1C1 + R4 9.91 kΩ / C4 10.58 nF | step (out, mid), sine (13 points), PWM |
| `R100` | R1C1 + R5 99.5 kΩ / C5 0.943 nF | step (out, mid), sine (13 points), PWM |

Signals: step = 0–5 V square wave at 100 Hz (1 ms/div; B1 at 100 µs/div);
sine = 5 Vpp, 0 V offset; PWM = 0–5 V pulse, 10 kHz, 20 µs/div.
`_out` = CH2 on second_out, `_mid` = CH2 on ladder_mid.

Notes
- L1_step_out_repeat, R10_step_out and R10_step_mid were captured on the falling edge
  (the circuit is linear, so the analysis normalises them like a rising step).
- CH2 was at 1 V/div for all B2 and L2 sine points and at 1–1.2 V/div for R10, which is coarse
  at 10–20 kHz (50k/100k for B2). For R100 the CH2 scale was adjusted at every point, down to 10 mV/div.
- L1_step_out_repeat.png was saved in preview mode and R100_f20k.png at another time base
  than its CSV; use the CSV files. R100_f10 has no screenshot.
