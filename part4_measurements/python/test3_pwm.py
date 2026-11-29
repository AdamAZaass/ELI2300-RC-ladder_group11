# ELI2300 Part 4 - Test 3: 10 kHz PWM through the filters
#
# The generator gives a 0-5 V pulse at 10 kHz with duty cycle 25, 50 and 75 %.
# CH1 = vin, CH2 = the output (one_out or second_out). For every recording we
# find the mean output and the ripple (peak-to-peak), and compare them with the
# circuit model and with the LTspice results of Part 2 (candidate 721).
#
# Run test1_step.py first: the last panel uses its settling times.
# Saves: figures/fig_pwm_waveforms.png, figures/fig_pwm_results.png, results/pwm_results.csv

import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import lsim

from part4_tools import (circuits, input_colour, read_scope_file, smooth, circuit_model,
                         save_table, save_figure, use_plot_style, result_folder)

use_plot_style()

pwm_frequency = 10e3
v_high = 5.0
duty_cycles = [25, 50, 75]
file_start = {"single": "B_single/B3", "ladder": "L_ladder/L3", "R10": "R10/R10", "R100": "R100/R100"}

# LTspice ripple of Part 2 (candidate 721; peak-to-peak, V). 3A = ideal circuit, 3B = bench-matched (50 % only)
ltspice_3A = {"single": [0.9233, 1.2244, 0.9228], "ladder": [0.1092, 0.1467, 0.1091],
              "R10":    [0.1144, 0.1532, 0.1143], "R100":   [0.1148, 0.1538, 0.1148]}
ltspice_3B = {"single": 1.1523, "ladder": 0.1413}


def simulate_pwm(circuit, duty):
    """Run the model with the PWM input for 60 periods (long enough to settle)
    and return the output during the last period."""
    points_per_period = 400
    t = np.arange(60 * points_per_period) / (points_per_period * pwm_frequency)
    position_in_period = (t * pwm_frequency) % 1
    vs = np.where(position_in_period < duty / 100, v_high, 0.0)
    t_out, v_out, states = lsim(circuit_model(circuit), vs, t)
    return v_out[-points_per_period:]


rows = []
waveforms = {}

for circuit in circuits:
    for i, duty in enumerate(duty_cycles):
        t, vin, vout = read_scope_file(f"{file_start[circuit]}_pwm_D{duty}.csv")

        # mean over whole periods only (a half period extra would shift it)
        whole_periods = int((t[-1] - t[0]) * pwm_frequency)
        inside = t < t[0] + whole_periods / pwm_frequency
        mean_out = np.mean(vout[inside])

        # ripple: lightly smoothed output, skipping the ends of the record
        vout_smooth = smooth(vout, 125)
        ripple = np.max(vout_smooth[1000:-1000]) - np.min(vout_smooth[1000:-1000])

        model = simulate_pwm(circuit, duty)
        rows.append({
            "circuit": circuit, "duty_pct": duty,
            "vin_mean_V": np.mean(vin[inside]), "vout_mean_V": mean_out,
            "ideal_mean_V": duty / 100 * v_high, "model_mean_V": np.mean(model),
            "mean_error_pct": 100 * (mean_out / (duty / 100 * v_high) - 1),
            "ripple_V": ripple, "model_ripple_V": np.max(model) - np.min(model),
            "ltspice_3A_ripple_V": ltspice_3A[circuit][i],
            "ltspice_3B_ripple_V": ltspice_3B.get(circuit, np.nan) if duty == 50 else np.nan,
        })

        # keep one period for the plot, starting where vin goes high
        vin_smooth = smooth(vin, 125)
        rising = np.where((vin_smooth[1000:-1] < 2.5) & (vin_smooth[1001:] >= 2.5))[0]
        start = 1000 + rising[0]
        waveforms[circuit, duty] = (t[start:] - t[start], vin_smooth[start:], vout_smooth[start:])


# ---------------------------------------------------------------------------
# Print the results
# ---------------------------------------------------------------------------
print()
print("TEST 3 - PWM 10 kHz   (all values in V)")
print()
print(f"{'Circuit':8} {'D':>4} {'Mean':>7} {'D*5V':>6} {'Error':>7}   |"
      f"{'Ripple':>8} {'Model':>7} {'LTspice 3A':>11} {'3B':>7}")
for r in rows:
    print(f"{r['circuit']:8} {r['duty_pct']:3d}% {r['vout_mean_V']:7.3f} {r['ideal_mean_V']:6.2f} "
          f"{r['mean_error_pct']:6.1f}%   |{r['ripple_V']:8.3f} {r['model_ripple_V']:7.3f} "
          f"{r['ltspice_3A_ripple_V']:11.3f} {r['ltspice_3B_ripple_V']:7.3f}")
print()
ripple = {}
for r in rows:
    ripple[r["circuit"], r["duty_pct"]] = r["ripple_V"]
print("Ripple reduction, single stage / ladder:")
for duty in duty_cycles:
    print(f"  D = {duty} %:  {ripple['single', duty] / ripple['ladder', duty]:.1f} times smaller")
print()
save_table("pwm_results.csv", rows)


# ---------------------------------------------------------------------------
# Figure 1: one PWM period for the single stage and the ladder
# ---------------------------------------------------------------------------
fig, axes = plt.subplots(1, 3, figsize=(10, 3.4), sharey=True)
for ax, duty, letter in zip(axes, duty_cycles, "abc"):
    t, vin, v = waveforms["single", duty]
    one_period = t < 0.995 / pwm_frequency
    ax.plot(t[one_period] * 1e6, vin[one_period], color=input_colour, lw=1.2,
            label="$v_{in}$ (PWM)" if duty == 25 else None)
    ax.plot(t[one_period] * 1e6, v[one_period], color=circuits["single"]["colour"], lw=2,
            label="one_out (single stage)" if duty == 25 else None)
    t, vin, v = waveforms["ladder", duty]
    one_period = t < 0.995 / pwm_frequency
    ax.plot(t[one_period] * 1e6, v[one_period], color=circuits["ladder"]["colour"], lw=2,
            label="second_out (ladder)" if duty == 25 else None)
    ax.axhline(duty / 100 * v_high, color="black", lw=0.8, ls="--",
               label="ideal mean D·5 V" if duty == 25 else None)
    ax.set_title(f"({letter}) D = {duty} %", loc="left")
    ax.set_xlabel("Time (µs)")
    ax.set_xlim(0, 100)
axes[0].set_ylabel("Voltage (V)")
axes[0].set_ylim(-0.3, 5.5)
fig.legend(loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(rect=(0, 0, 1, 0.9))
save_figure(fig, "fig_pwm_waveforms.png")


# ---------------------------------------------------------------------------
# Figure 2: (a) mean, (b) ripple, (c) ripple against speed
# ---------------------------------------------------------------------------
# settling times from Test 1
settling = {}
with open(result_folder / "step_results.csv") as f:
    columns = f.readline().strip().split(",")
    for line in f:
        values = dict(zip(columns, line.strip().split(",")))
        if values["node"] == "output" and "repeat" not in values["file"]:
            settling[values["circuit"]] = (float(values["settle_ms"]), float(values["ltspice_1A_settle_ms"]))

fig, (mean_ax, ripple_ax, trade_ax) = plt.subplots(1, 3, figsize=(10, 3.4))

for circuit in circuits:
    colour = circuits[circuit]["colour"]
    mean_error = []
    measured_ripple = []
    for r in rows:
        if r["circuit"] == circuit:
            mean_error.append(r["mean_error_pct"])
            measured_ripple.append(r["ripple_V"])

    mean_ax.plot(duty_cycles, mean_error, "-o", color=colour, label=circuits[circuit]["label"])
    ripple_ax.plot(duty_cycles, measured_ripple, "-o", color=colour)
    ripple_ax.plot(duty_cycles, ltspice_3A[circuit], "--o", color=colour, mfc="white", lw=1)

    ts_measured, ts_ltspice = settling[circuit]
    trade_ax.plot(ts_measured, ripple[circuit, 50], "o", color=colour, ms=7)
    trade_ax.plot(ts_ltspice, ltspice_3A[circuit][1], "o", color=colour, mfc="white", ms=7)

mean_ax.axhline(0, color="grey", lw=0.8)
mean_ax.set_ylim(-2, 1)
mean_ax.set_ylabel("Mean output vs. D·5 V (%)")
mean_ax.set_title("(a) Mean output", loc="left")

ripple_ax.set_ylim(0, 1.35)
ripple_ax.set_ylabel("Ripple, peak-to-peak (V)")
ripple_ax.set_title("(b) Ripple", loc="left")

for ax in (mean_ax, ripple_ax):
    ax.set_xticks(duty_cycles)
    ax.set_xlabel("Duty cycle D (%)")

# names next to the points in (c)
trade_ax.annotate("single stage", (settling["single"][0], ripple["single", 50]), xytext=(10, -10),
                  textcoords="offset points", fontsize=8)
trade_ax.annotate("ladder", (settling["ladder"][0], ripple["ladder", 50]), xytext=(-5, 10),
                  textcoords="offset points", fontsize=8, ha="right")
trade_ax.annotate("R10", (settling["R10"][0], ripple["R10", 50]), xytext=(6, 8),
                  textcoords="offset points", fontsize=8)
trade_ax.annotate("R100", (settling["R100"][0], ripple["R100", 50]), xytext=(-10, 8),
                  textcoords="offset points", fontsize=8, ha="right")
trade_ax.set_ylim(0, 1.4)
trade_ax.set_xlim(0.3, 1.3)
trade_ax.set_xlabel("2 % settling time of a step (ms)")
trade_ax.set_ylabel("Ripple at D = 50 % (V)")
trade_ax.set_title("(c) Less ripple costs speed", loc="left")

mean_ax.plot([], [], "-o", color="grey", label="measured")
mean_ax.plot([], [], "--o", color="grey", mfc="white", lw=1, label="LTspice, ideal (Part 2)")
fig.legend(loc="upper center", ncol=6, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(rect=(0, 0, 1, 0.9))
save_figure(fig, "fig_pwm_results.png")

print()
print("Close the figure windows to finish.")
plt.show()
