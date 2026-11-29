# ELI2300 Part 4 - Test 2: frequency response (Bode plot)
#
# The generator gives a 5 Vpp sine, one frequency per recording. CH1 = vin at the
# circuit input, CH2 = the output (one_out or second_out). For every recording we
# fit a sine to both channels and get the gain |vout/vin| and the phase.
#
# Saves: figures/fig_bode.png, figures/fig_corner_frequency.png (zoom on -3 dB),
#        results/bode_results.csv, results/bode_summary.csv

import numpy as np
import matplotlib.pyplot as plt

from part4_tools import (circuits, read_scope_file, transfer_function, save_table, save_figure,
                         use_plot_style, resistor_tolerance, capacitor_tolerance)

use_plot_style()

# LTspice results of Part 2 (candidate 721; test 2A, ideal circuit)
ltspice_2A = {
    "single": {"f3dB": 1591.6, "gain_10k": -16.07, "phase_10k": -80.96},
    "ladder": {"f3dB": 595.6,  "gain_10k": -32.64, "phase_10k": -153.90},
    "R10":    {"f3dB": 956.1,  "gain_10k": -32.19, "phase_10k": -161.07},
    "R100":   {"f3dB": 1017.1, "gain_10k": -32.15, "phase_10k": -161.83},
}

# frequency in Hz and the end of the file name
frequencies = [(10, "10"), (20, "20"), (50, "50"), (100, "100"), (200, "200"), (500, "500"),
               (600, "600"), (1000, "1k"), (1590, "1590"), (2000, "2k"), (5000, "5k"),
               (10000, "10k"), (20000, "20k")]
file_start = {"single": "B_single/B2_f", "ladder": "L_ladder/L2_f", "R10": "R10/R10_f", "R100": "R100/R100_f"}


def fit_sine(t, v, f):
    """Fit v = a*cos(wt) + b*sin(wt) + c at the known frequency f.
    Returns the amplitude and the phase in degrees."""
    w = 2 * np.pi * f
    M = np.column_stack([np.cos(w * t), np.sin(w * t), np.ones(len(t))])
    a, b, c = np.linalg.lstsq(M, v, rcond=None)[0]
    amplitude = np.sqrt(a**2 + b**2)
    phase = np.degrees(np.arctan2(a, b))
    return amplitude, phase


def lag_in_degrees(phase):
    """Write a phase between -270 and +90 degrees (a low-pass filter only lags)."""
    return (phase + 270) % 360 - 270


def gain_dB(H):
    return 20 * np.log10(abs(H))


def model_f3dB(circuit, R_factor=1.0, C_factor=1.0):
    f = np.geomspace(10, 1e5, 20000)
    gain = gain_dB(transfer_function(circuit, f, R_factor, C_factor))
    return f[np.argmax(gain - gain[0] < -3.01)]


rows = []
summary = []
measured = {}
fitted_k = {}          # how far the model curve was moved sideways to fit

for circuit in circuits:
    files = list(frequencies)
    if circuit == "single":
        files = files + [(50000, "50k"), (100000, "100k")]

    f_list, gain_list, phase_list = [], [], []
    for f, ending in files:
        t, vin, vout = read_scope_file(file_start[circuit] + ending + ".csv")
        amp_in, phase_in = fit_sine(t, vin, f)
        amp_out, phase_out = fit_sine(t, vout, f)
        gain = 20 * np.log10(amp_out / amp_in)
        phase = lag_in_degrees(phase_out - phase_in)

        H = transfer_function(circuit, f)
        f_list.append(f)
        gain_list.append(gain)
        phase_list.append(phase)
        rows.append({"circuit": circuit, "f_Hz": f, "vin_pp_V": 2 * amp_in, "vout_pp_V": 2 * amp_out,
                     "gain_dB": gain, "phase_deg": phase,
                     "model_gain_dB": gain_dB(H), "model_phase_deg": lag_in_degrees(np.degrees(np.angle(H)))})

    f_list = np.array(f_list)
    gain_list = np.array(gain_list)
    phase_list = np.array(phase_list)
    measured[circuit] = (f_list, gain_list, phase_list)

    # Measured -3 dB frequency.
    # Our points are far apart near -3 dB (600 Hz, 1 kHz, 1.59 kHz), so instead of
    # drawing a straight line between two points we move the model curve sideways
    # (f -> k*f) until it fits the measured points above -20 dB, and read -3 dB there.
    use = gain_list > -20
    best_k, best_error = 1.0, None
    for k in np.geomspace(0.8, 1.25, 2001):
        error = np.sum((gain_dB(transfer_function(circuit, f_list[use] / k)) - gain_list[use])**2)
        if best_error is None or error < best_error:
            best_k, best_error = k, error
    fitted_k[circuit] = best_k

    at_10k = list(f_list).index(10000)
    summary.append({
        "circuit": circuit,
        "f3dB_measured_Hz": best_k * model_f3dB(circuit),
        "f3dB_model_Hz": model_f3dB(circuit),
        "f3dB_model_lowest_Hz": model_f3dB(circuit, 1 + resistor_tolerance, 1 + capacitor_tolerance),
        "f3dB_model_highest_Hz": model_f3dB(circuit, 1 - resistor_tolerance, 1 - capacitor_tolerance),
        "f3dB_ltspice_Hz": ltspice_2A[circuit]["f3dB"],
        "gain_10k_measured_dB": gain_list[at_10k], "gain_10k_ltspice_dB": ltspice_2A[circuit]["gain_10k"],
        "phase_10k_measured_deg": phase_list[at_10k], "phase_10k_ltspice_deg": ltspice_2A[circuit]["phase_10k"],
    })


# ---------------------------------------------------------------------------
# Print the results
# ---------------------------------------------------------------------------
print()
print("TEST 2 - FREQUENCY RESPONSE")
print()
print(f"{'Circuit':10} {'f-3dB measured':>15} {'model':>8} {'model range':>14} {'LTspice':>9}   |"
      f"{'gain 10 kHz':>12} {'LTspice':>9}")
for s in summary:
    print(f"{s['circuit']:10} {s['f3dB_measured_Hz']:12.0f} Hz {s['f3dB_model_Hz']:8.0f} "
          f"{s['f3dB_model_lowest_Hz']:7.0f} -{s['f3dB_model_highest_Hz']:5.0f} {s['f3dB_ltspice_Hz']:9.0f}   |"
          f"{s['gain_10k_measured_dB']:9.1f} dB {s['gain_10k_ltspice_dB']:9.1f}")
print("(LTspice = Part 2 ideal circuit, test 2A)")
print()
save_table("bode_results.csv", rows)
save_table("bode_summary.csv", summary)


# ---------------------------------------------------------------------------
# Figure: gain and phase on top, measured minus model underneath
# ---------------------------------------------------------------------------
fig, axes = plt.subplots(2, 2, figsize=(9, 6), sharex=True, gridspec_kw={"height_ratios": [2.2, 1]})
gain_ax, phase_ax = axes[0]
gain_err_ax, phase_err_ax = axes[1]

for circuit in circuits:
    f, gain, phase = measured[circuit]
    colour = circuits[circuit]["colour"]
    f_line = np.geomspace(8, f.max() * 1.25, 400)
    H_line = transfer_function(circuit, f_line)
    H = transfer_function(circuit, f)

    # measured = line with circles, model = thin dashed line
    gain_ax.semilogx(f, gain, "-o", color=colour, label=circuits[circuit]["label"])
    gain_ax.semilogx(f_line, gain_dB(H_line), "--", color=colour, lw=0.9, alpha=0.8)
    phase_ax.semilogx(f, phase, "-o", color=colour)
    phase_ax.semilogx(f_line, lag_in_degrees(np.degrees(np.angle(H_line))), "--", color=colour, lw=0.9, alpha=0.8)
    gain_err_ax.semilogx(f, gain - gain_dB(H), "-o", color=colour, ms=4)
    phase_err_ax.semilogx(f, phase - lag_in_degrees(np.degrees(np.angle(H))), "-o", color=colour, ms=4)

gain_ax.plot([], [], "--", color="grey", lw=0.9, label="model")
gain_ax.axhline(-3, color="grey", ls=":", lw=1)
gain_ax.text(1.1e5, -2.6, "-3 dB", color="grey", ha="right", va="bottom", fontsize=8)
gain_ax.set_ylim(-60, 3)
gain_ax.set_ylabel("Gain (dB)")
gain_ax.set_title("(a) Gain $|v_{out}/v_{in}|$", loc="left")

phase_ax.set_ylim(-190, 5)
phase_ax.set_yticks([0, -45, -90, -135, -180])
phase_ax.set_ylabel("Phase (°)")
phase_ax.set_title("(b) Phase of $v_{out}$ relative to $v_{in}$", loc="left")

gain_err_ax.set_ylim(-3.5, 1.5)
gain_err_ax.set_ylabel("Meas. − model (dB)")
gain_err_ax.set_title("(c) Gain difference", loc="left")

phase_err_ax.set_ylim(-5, 15)
phase_err_ax.set_ylabel("Meas. − model (°)")
phase_err_ax.set_title("(d) Phase difference", loc="left")

for ax in (gain_err_ax, phase_err_ax):
    ax.axhline(0, color="grey", lw=0.8)
    ax.set_xlabel("Frequency (Hz)")
for ax in (gain_ax, phase_ax, gain_err_ax, phase_err_ax):
    ax.set_xlim(8, 1.3e5)
    ax.grid(True, which="both")

fig.legend(loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(rect=(0, 0, 1, 0.95))
save_figure(fig, "fig_bode.png")



# ---------------------------------------------------------------------------
# Figure 2: the corner frequency (-3 dB point) of every circuit
#   (a) gain near -3 dB: measured points and the model moved sideways to fit them
#   (b) measured f-3dB (bars), model range (black line) and LTspice (white square)
# ---------------------------------------------------------------------------
short_name = {"single": "Single stage", "ladder": "Ladder", "R10": "R10", "R100": "R100"}

fig, (zoom_ax, bar_ax) = plt.subplots(1, 2, figsize=(9, 4), gridspec_kw={"width_ratios": [1.4, 1]})

for s in summary:
    circuit = s["circuit"]
    f, gain, phase = measured[circuit]
    colour = circuits[circuit]["colour"]
    f3 = s["f3dB_measured_Hz"]
    f_line = np.geomspace(100, 1e4, 400)
    fitted = gain_dB(transfer_function(circuit, f_line / fitted_k[circuit]))
    gain_at_f3 = gain_dB(transfer_function(circuit, np.array([f3 / fitted_k[circuit]])))[0]

    zoom_ax.semilogx(f_line, fitted, "-", color=colour, lw=1.4)
    zoom_ax.semilogx(f, gain, "o", color=colour, ms=5)
    zoom_ax.plot(f3, gain_at_f3, "o", color=colour, mfc="white", ms=9, mew=2,
                 label=f"{short_name[circuit]}: {f3:.0f} Hz")

zoom_ax.axhline(-3, color="grey", ls=":", lw=1)
zoom_ax.text(110, -2.85, "-3 dB", color="grey", va="bottom", fontsize=9)
zoom_ax.set_xlim(100, 1e4)
zoom_ax.set_ylim(-12, 1)
zoom_ax.set_xlabel("Frequency (Hz)")
zoom_ax.set_ylabel("Gain (dB)")
zoom_ax.set_title("(a) Gain near the corner (open circle = $f_{-3dB}$)", loc="left")
zoom_ax.grid(True, which="both")
zoom_ax.legend(loc="lower left", fontsize=9, title="$f_{-3dB}$ measured", title_fontsize=9)

for i, s in enumerate(summary):
    colour = circuits[s["circuit"]]["colour"]
    bar_ax.bar(i, s["f3dB_measured_Hz"], width=0.6, color=colour, alpha=0.85)
    bar_ax.plot([i, i], [s["f3dB_model_lowest_Hz"], s["f3dB_model_highest_Hz"]], color="black", lw=1.5)
    bar_ax.plot(i, s["f3dB_ltspice_Hz"], "s", color="black", mfc="white", ms=6)
    bar_ax.text(i, s["f3dB_model_highest_Hz"] + 40, f"{s['f3dB_measured_Hz']:.0f}", ha="center",
                va="bottom", fontsize=9)

bar_ax.plot([], [], color="black", lw=1.5, label="model range")
bar_ax.plot([], [], "s", color="black", mfc="white", label="LTspice")
bar_ax.set_xticks(range(len(summary)), [short_name[s["circuit"]] for s in summary])
bar_ax.set_ylim(0, 2000)
bar_ax.set_ylabel("$f_{-3dB}$ (Hz)")
bar_ax.set_title("(b) Corner frequency", loc="left")
bar_ax.grid(False, axis="x")
bar_ax.legend(loc="upper right", fontsize=9)

fig.tight_layout()
save_figure(fig, "fig_corner_frequency.png")

print()
print("Close the figure windows to finish.")
plt.show()
