# ELI2300 Part 4 - Test 1: step response
#
# The generator gives a 0-5 V square wave (100 Hz). The scope measures vin on CH1
# and the node under test on CH2. For every recording we find the rise time
# (10-90 %), the time to 63.2 % and the 2 % settling time, and compare them with
# the circuit model and with the LTspice results of Part 2 (candidate 721).
#
# Saves: figures/fig_step_single_ladder.png, figures/fig_step_loading.png,
#        figures/fig_step_details.png (every output with t_r, t63 and t_s marked),
#        results/step_results.csv

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy.optimize import curve_fit
from scipy.signal import step

from part4_tools import (circuits, input_colour, read_scope_file, smooth, circuit_model,
                         save_table, save_figure, use_plot_style,
                         R1, C1, R_generator, resistor_tolerance, capacitor_tolerance,
                         generator_tolerance)

use_plot_style()

# LTspice results of Part 2 (candidate 721) in ms.  1A = ideal circuit, 1B = bench-matched
ltspice_1A = {
    "single output": {"rise": 0.2197, "t63": 0.1000, "settle": 0.3912},
    "ladder output": {"rise": 0.5858, "t63": 0.3030, "settle": 1.0655},
    "R10 output":    {"rise": 0.3608, "t63": 0.2222, "settle": 0.6390},
    "R100 output":   {"rise": 0.3383, "t63": 0.2153, "settle": 0.5891},
    "ladder middle": {"rise": np.nan, "t63": 0.1789, "settle": np.nan},
    "R10 middle":    {"rise": np.nan, "t63": 0.1052, "settle": np.nan},
    "R100 middle":   {"rise": np.nan, "t63": 0.1005, "settle": np.nan},
}
ltspice_1B = {
    "single output": {"rise": 0.2341, "t63": 0.1065, "settle": 0.4172},
    "ladder output": {"rise": 0.5995, "t63": 0.3097, "settle": 1.0921},
}

recordings = [
    {"file": "B_single/B1_step_rise.csv",       "circuit": "single", "node": "output"},
    {"file": "L_ladder/L1_step_out.csv",        "circuit": "ladder", "node": "output"},
    {"file": "L_ladder/L1_step_mid.csv",        "circuit": "ladder", "node": "middle"},
    {"file": "L_ladder/L1_step_out_repeat.csv", "circuit": "ladder", "node": "output"},
    {"file": "R10/R10_step_out.csv",            "circuit": "R10",    "node": "output"},
    {"file": "R10/R10_step_mid.csv",            "circuit": "R10",    "node": "middle"},
    {"file": "R100/R100_step_out.csv",          "circuit": "R100",   "node": "output"},
    {"file": "R100/R100_step_mid.csv",          "circuit": "R100",   "node": "middle"},
]


def response_times(t, y):
    """Times for a step that goes from 0 to 1 (t = 0 at the input edge)."""
    t10 = t[np.argmax(y >= 0.1)]
    t63 = t[np.argmax(y >= 0.632)]
    t90 = t[np.argmax(y >= 0.9)]
    outside_band = np.where(abs(y - 1) > 0.02)[0]
    settle = t[outside_band[-1]]
    return {"rise": t90 - t10, "t63": t63, "settle": settle, "t10": t10, "t90": t90}


def model_step(circuit, node, t, **settings):
    """Model step response, scaled to go from 0 to 1."""
    t_model = np.linspace(0, 5e-3, 50001)
    t_model, y_model = step(circuit_model(circuit, node, **settings), T=t_model)
    y_model = y_model / y_model[-1]
    return np.interp(t, t_model, y_model)


rows = []
curves = {}
t_model = np.linspace(0, 4e-3, 40001)

for rec in recordings:
    t, vin, vout = read_scope_file(rec["file"])
    vin = smooth(vin)
    vout = smooth(vout)
    name = rec["file"].split("/")[-1].replace(".csv", "")

    # 1) Put t = 0 at the input edge.
    #    Some files caught the falling edge. The circuit is linear, so a falling
    #    step looks exactly like a rising one once it is scaled from 0 to 1.
    vin_before = np.mean(vin[(t > -0.3e-3) & (t < -0.02e-3)])
    vin_after = np.mean(vin[(t > 0.3e-3) & (t < 0.45e-3)])
    rising = vin_after > vin_before
    halfway = (vin_before + vin_after) / 2
    first = np.argmax(t > -0.1e-3)
    if rising:
        edge = first + np.argmax(vin[first:] > halfway)
    else:
        edge = first + np.argmax(vin[first:] < halfway)
    t = t - t[edge]

    # 2) Start and end value of the output.
    #    B1 was recorded at 100 us/div and ends 0.5 ms after the edge, so the end
    #    value comes from an exponential fit. The others have 5 ms of data.
    v_start = np.mean(vout[(t > -0.3e-3) & (t < -0.02e-3)])
    tau_fit = np.nan
    if t[-1] > 3e-3:
        v_end = np.mean(vout[(t > 3e-3) & (t < t[-1] - 0.1e-3)])
    else:
        def exponential(t, tau, v_end):
            return v_start + (v_end - v_start) * (1 - np.exp(-t / tau))
        use = (t > 0) & (t < t[-1] - 5e-6)
        fitted, _ = curve_fit(exponential, t[use], vout[use], p0=[1e-4, 5])
        tau_fit, v_end = fitted

    # 3) Scale to 0 -> 1 and read off the times
    y = (vout - v_start) / (v_end - v_start)
    after_edge = (t >= 0) & (t < t[-1] - 0.1e-3)
    measured = response_times(t[after_edge], y[after_edge])
    if not np.isnan(tau_fit):
        measured["settle"] = tau_fit * np.log(50)       # first order: 2 % after 3.91 tau

    # 4) Model with the measured parts, and the slowest / fastest model
    #    allowed by the multimeter accuracy
    model = response_times(t_model, model_step(rec["circuit"], rec["node"], t_model))
    slow = response_times(t_model, model_step(rec["circuit"], rec["node"], t_model,
                                              R_source=R_generator + generator_tolerance,
                                              R_factor=1 + resistor_tolerance,
                                              C_factor=1 + capacitor_tolerance))
    fast = response_times(t_model, model_step(rec["circuit"], rec["node"], t_model,
                                              R_source=R_generator - generator_tolerance,
                                              R_factor=1 - resistor_tolerance,
                                              C_factor=1 - capacitor_tolerance))

    key = rec["circuit"] + " " + rec["node"]
    lt_a = ltspice_1A.get(key, {"rise": np.nan, "t63": np.nan, "settle": np.nan})
    lt_b = ltspice_1B.get(key, {"rise": np.nan, "t63": np.nan, "settle": np.nan})

    curves[name] = {"t": t, "y": y, "vin": vin, "vout": vout, "v_start": v_start, "v_end": v_end,
                    "times": measured, "model_times": model, "tau_fit": tau_fit}
    rows.append({
        "file": name, "circuit": rec["circuit"], "node": rec["node"],
        "edge": "rising" if rising else "falling",
        "rise_ms": measured["rise"] * 1e3, "t63_ms": measured["t63"] * 1e3,
        "settle_ms": measured["settle"] * 1e3,
        "model_rise_ms": model["rise"] * 1e3, "model_t63_ms": model["t63"] * 1e3,
        "model_settle_ms": model["settle"] * 1e3,
        "model_settle_fastest_ms": fast["settle"] * 1e3, "model_settle_slowest_ms": slow["settle"] * 1e3,
        "ltspice_1A_rise_ms": lt_a["rise"], "ltspice_1A_t63_ms": lt_a["t63"],
        "ltspice_1A_settle_ms": lt_a["settle"],
        "ltspice_1B_rise_ms": lt_b["rise"], "ltspice_1B_t63_ms": lt_b["t63"],
        "ltspice_1B_settle_ms": lt_b["settle"],
        "tau_fit_us": tau_fit * 1e6,
    })


# ---------------------------------------------------------------------------
# Print the results
# ---------------------------------------------------------------------------
print()
print("TEST 1 - STEP RESPONSE   (all times in ms)")
print()
print(f"{'Recording':20} {'Rise':>6} {'63.2%':>6} {'Settle':>7}   |"
      f"{'Model rise':>11} {'63.2%':>6} {'Settle':>7} {'Range':>14}   |"
      f"{'LTspice 1A':>11} {'1B':>6}")
for r in rows:
    print(f"{r['file']:20} {r['rise_ms']:6.3f} {r['t63_ms']:6.3f} {r['settle_ms']:7.3f}   |"
          f"{r['model_rise_ms']:11.3f} {r['model_t63_ms']:6.3f} {r['model_settle_ms']:7.3f} "
          f"{r['model_settle_fastest_ms']:6.3f} - {r['model_settle_slowest_ms']:5.3f}   |"
          f"{r['ltspice_1A_settle_ms']:11.3f} {r['ltspice_1B_settle_ms']:6.3f}")
print("(LTspice columns show the settling time)")
print()
print("Single-stage time constant")
print(f"  from the fit         {rows[0]['tau_fit_us']:6.1f} us")
print(f"  (R1 + Rgen) * C1     {(R1 + R_generator) * C1 * 1e6:6.1f} us")
print(f"  R1 * C1              {R1 * C1 * 1e6:6.1f} us")
print()
first, repeat = rows[1], rows[3]
change = 100 * (repeat["settle_ms"] / first["settle_ms"] - 1)
print("Repeatability, ladder output (L1 and L1 repeat)")
print(f"  63.2 % time   {first['t63_ms']:.3f} / {repeat['t63_ms']:.3f} ms")
print(f"  settling time {first['settle_ms']:.3f} / {repeat['settle_ms']:.3f} ms  ({change:+.1f} %)")
print()
save_table("step_results.csv", rows)


# ---------------------------------------------------------------------------
# Figure 1: single stage and the ladder, in volts
# ---------------------------------------------------------------------------
fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.6))

c = curves["B1_step_rise"]
show = (c["t"] > -0.05e-3) & (c["t"] < 0.5e-3)
t_line = np.linspace(0, 0.5e-3, 500)
left.plot(c["t"][show] * 1e3, c["vin"][show], color=input_colour, label="$v_{in}$ (CH1)")
left.plot(c["t"][show] * 1e3, c["vout"][show], color=circuits["single"]["colour"], lw=2.2,
          label="one_out (CH2)")
left.plot(t_line * 1e3, c["v_start"] + (c["v_end"] - c["v_start"]) * model_step("single", "output", t_line),
          "k--", lw=1)
left.set_title("(a) Single stage", loc="left")

t_line = np.linspace(0, 2e-3, 800)
c = curves["L1_step_mid"]
show = (c["t"] > -0.1e-3) & (c["t"] < 2e-3)
right.plot(c["t"][show] * 1e3, c["vin"][show], color=input_colour)
right.plot(c["t"][show] * 1e3, c["vout"][show], color="#f9b48f", lw=2.2, label="ladder_mid (CH2)")
right.plot(t_line * 1e3, c["v_start"] + (c["v_end"] - c["v_start"]) * model_step("ladder", "middle", t_line),
           "k--", lw=1)
c = curves["L1_step_out"]
right.plot(c["t"][show] * 1e3, c["vout"][show], color=circuits["ladder"]["colour"], lw=2.2,
           label="second_out (CH2)")
right.plot(t_line * 1e3, c["v_start"] + (c["v_end"] - c["v_start"]) * model_step("ladder", "output", t_line),
           "k--", lw=1, label="model")
right.set_title("(b) Two equal stages (ladder)", loc="left")

for ax in (left, right):
    ax.set_xlabel("Time after the input edge (ms)")
    ax.set_ylabel("Voltage (V)")
    ax.set_ylim(-0.2, 5.4)

fig.legend(loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(rect=(0, 0, 1, 0.92))
save_figure(fig, "fig_step_single_ladder.png")


# ---------------------------------------------------------------------------
# Figure 2: loading - the first node and the output of every circuit (0 -> 1)
# ---------------------------------------------------------------------------
fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.6), sharey=True)

c = curves["B1_step_rise"]
show = (c["t"] >= 0) & (c["t"] < 0.5e-3)
left.plot(c["t"][show] * 1e3, c["y"][show], color=circuits["single"]["colour"], lw=2,
          label=circuits["single"]["label"])
right.plot(c["t"][show] * 1e3, c["y"][show], color=circuits["single"]["colour"], lw=2)

for circuit, prefix in [("ladder", "L1"), ("R10", "R10"), ("R100", "R100")]:
    colour = circuits[circuit]["colour"]
    c = curves[prefix + "_step_mid"]
    show = (c["t"] >= 0) & (c["t"] < 1.6e-3)
    left.plot(c["t"][show] * 1e3, c["y"][show], color=colour, lw=2, label=circuits[circuit]["label"])
    c = curves[prefix + "_step_out"]
    show = (c["t"] >= 0) & (c["t"] < 1.6e-3)
    right.plot(c["t"][show] * 1e3, c["y"][show], color=colour, lw=2)

left.set_title("(a) First node: one_out / ladder_mid", loc="left")
right.set_title("(b) Output: one_out / second_out", loc="left")
left.set_ylabel("Normalised voltage")
for ax in (left, right):
    ax.axhline(0.632, color="grey", lw=0.8, ls="--")
    ax.text(1.58, 0.60, "63.2 %", color="grey", ha="right", va="top", fontsize=8)
    ax.set_xlim(0, 1.6)
    ax.set_ylim(-0.03, 1.08)
    ax.set_xlabel("Time after the input edge (ms)")

fig.legend(loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(rect=(0, 0, 1, 0.92))
save_figure(fig, "fig_step_loading.png")


# ---------------------------------------------------------------------------
# Figure 3: step response of every output with the settling time marked
#   t_s = 2 % settling time: after this the output stays inside 98-102 %
#   (the rise time t_r and the 63.2 % time t63 are written in each panel)
# ---------------------------------------------------------------------------
fig, axes = plt.subplots(2, 2, figsize=(9, 6), sharex=True, sharey=True)
outputs = [("B1_step_rise", "single", "one_out"), ("L1_step_out", "ladder", "second_out"),
           ("R10_step_out", "R10", "second_out"), ("R100_step_out", "R100", "second_out")]
t_line = np.linspace(0, 1.6e-3, 1601)

for ax, (name, circuit, node), letter in zip(axes.flat, outputs, "abcd"):
    c = curves[name]
    times = c["times"]
    colour = circuits[circuit]["colour"]
    t_end = min(1.6e-3, c["t"][-1] - 5e-6)             # skip the last samples (smoothing edge)
    show = (c["t"] >= 0) & (c["t"] < t_end)
    t_s = times["settle"] * 1e3

    ax.axhspan(0.98, 1.02, color="#e3e3e3", lw=0)                          # 2 % band
    ax.plot(t_line * 1e3, model_step(circuit, "output", t_line), "--", color="#9a9a9a", lw=1.2)
    ax.plot(c["t"][show] * 1e3, c["y"][show], color=colour, lw=2.2)

    # settling time: a vertical line and the value written next to it
    ax.axvline(t_s, color=colour, ls="--", lw=1.2)
    ax.plot(t_s, 0.98, "o", color=colour, ms=6)
    ax.text(t_s + 0.03, 0.55, f"$t_s$ = {t_s:.3f} ms", color=colour, fontsize=10, fontweight="bold")

    text = (f"$t_r$ = {times['rise'] * 1e3:.3f} ms\n"
            f"$t_{{63}}$ = {times['t63'] * 1e3:.3f} ms\n"
            f"model $t_s$ = {c['model_times']['settle'] * 1e3:.3f} ms")
    if not np.isnan(c["tau_fit"]):
        # B1 stops 0.52 ms after the edge, so t_s comes from the fitted tau (t_s = 3.91 tau)
        text += f"\n$t_s$ = 3.91$\\tau$ (recording ends at {c['t'][-1] * 1e3:.2f} ms)"
    ax.text(0.97, 0.06, text, transform=ax.transAxes, ha="right", va="bottom", fontsize=9,
            color="#333333", linespacing=1.5,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.9, "pad": 2})
    ax.set_title(f"({letter}) {circuits[circuit]['label']}, {node}", loc="left")
    ax.set_xlim(0, 1.6)
    ax.set_ylim(-0.02, 1.08)

for ax in axes[1]:
    ax.set_xlabel("Time after the input edge (ms)")
for ax in axes[:, 0]:
    ax.set_ylabel("Normalised output")

legend_items = [Line2D([], [], color="grey", lw=2.2, label="measured"),
                Line2D([], [], color="#9a9a9a", ls="--", lw=1.2, label="model"),
                Line2D([], [], color="grey", ls="--", lw=1.2, marker="o", label="settling time $t_s$"),
                Patch(color="#e3e3e3", label="final value $\\pm$2 %")]
fig.legend(handles=legend_items, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(rect=(0, 0, 1, 0.95))
save_figure(fig, "fig_step_details.png")

print()
print("Close the figure windows to finish.")
plt.show()
