# ELI2300 Part 4 - things that all three test scripts use:
# folders, component values, the circuit model, file reading and the plot style.

from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import StateSpace


# ---------------------------------------------------------------------------
# Folders (everything is found from where this file is)
# ---------------------------------------------------------------------------
project_folder = Path(__file__).resolve().parent.parent
data_folder = project_folder / "data"
figure_folder = project_folder / "figures"
result_folder = project_folder / "results"
figure_folder.mkdir(exist_ok=True)
result_folder.mkdir(exist_ok=True)


# ---------------------------------------------------------------------------
# Measured component values (multimeter, see data/components.csv)
# ---------------------------------------------------------------------------
R1 = 991            # ohm
C1 = 102.3e-9       # F

circuits = {
    "single": {"label": "Single stage",            "R2": None,    "C2": None,      "colour": "#257de0"},
    "ladder": {"label": "Ladder 1 k$\\Omega$/100 nF",  "R2": 993,     "C2": 98.39e-9,  "colour": "#f47230"},
    "R10":    {"label": "R10 10 k$\\Omega$/10 nF",     "R2": 9.91e3,  "C2": 10.58e-9,  "colour": "#00b894"},
    "R100":   {"label": "R100 100 k$\\Omega$/1 nF",    "R2": 99.5e3,  "C2": 0.943e-9,  "colour": "#191919"},
}

# The rest of the bench
R_generator = 60        # ohm, output resistance of the AFG1022 (from the vin drop at a step edge)
R_probe = 10e6          # ohm, TPP0200 probe ...
C_probe = 12e-12        # F,   ... in parallel with about 12 pF

# Accuracy of the multimeter (UT133B specification), used to give the model a range
resistor_tolerance = 0.01       # 1 %
capacitor_tolerance = 0.045     # 4.5 % (UT133B: 4 % + 5 digits)
generator_tolerance = 10        # ohm

input_colour = "#9a9a9a"        # vin is always grey


# ---------------------------------------------------------------------------
# Reading the scope files
# ---------------------------------------------------------------------------
def read_scope_file(file_name):
    """Read a Tektronix CSV file. Returns time, CH1 (vin) and CH2 (output)."""
    path = data_folder / file_name
    header_lines = 0
    with open(path) as f:
        for line in f:
            header_lines = header_lines + 1
            if line.startswith("TIME"):
                break
    data = np.loadtxt(path, delimiter=",", skiprows=header_lines)
    return data[:, 0], data[:, 1], data[:, 2]


def smooth(signal, samples=250):
    """Moving average. The scope trace moves in small steps, this evens them out."""
    window = np.ones(samples) / samples
    return np.convolve(signal, window, mode="same")


# ---------------------------------------------------------------------------
# The circuit model
# ---------------------------------------------------------------------------
def circuit_model(circuit, probe_on="output", R_source=R_generator,
                  R_factor=1.0, C_factor=1.0, with_probe=True):
    """State-space model of the circuit (states = capacitor voltages v1 and v2).

        C1 dv1/dt = (vs - v1)/(R_source + R1) - (v1 - v2)/R2
        C2 dv2/dt = (v1 - v2)/R2

    The CH2 probe (10 Mohm, 12 pF) is added to the node it is connected to.
    R_factor and C_factor scale all R and C, so the model can be run at the
    edges of the multimeter accuracy.
    """
    if with_probe:
        g_probe = 1 / R_probe
        c_probe = C_probe
    else:
        g_probe = 0
        c_probe = 0

    g1 = 1 / (R_source + R1 * R_factor)
    c1 = C1 * C_factor

    # single stage: one state, the probe sits on C1
    if circuits[circuit]["R2"] is None:
        A = [[-(g1 + g_probe) / (c1 + c_probe)]]
        B = [[g1 / (c1 + c_probe)]]
        C = [[1]]
        return StateSpace(A, B, C, [[0]])

    # two stages: the probe sits on the node we measure
    g2 = 1 / (circuits[circuit]["R2"] * R_factor)
    c2 = circuits[circuit]["C2"] * C_factor
    if probe_on == "middle":
        c1 = c1 + c_probe
        g1_probe, g2_probe = g_probe, 0
        C = [[1, 0]]
    else:
        c2 = c2 + c_probe
        g1_probe, g2_probe = 0, g_probe
        C = [[0, 1]]

    A = [[-(g1 + g2 + g1_probe) / c1, g2 / c1],
         [g2 / c2, -(g2 + g2_probe) / c2]]
    B = [[g1 / c1], [0]]
    return StateSpace(A, B, C, [[0]])


def transfer_function(circuit, f, R_factor=1.0, C_factor=1.0):
    """vout/vin at the frequencies f (Hz). vin is measured at the circuit input,
    so the generator resistance is not part of it. The probe is on the output."""
    s = 2j * np.pi * f
    Z_probe = parallel(R_probe, 1 / (s * C_probe))
    r1 = R1 * R_factor
    c1 = C1 * C_factor

    if circuits[circuit]["R2"] is None:
        Z_first = parallel(1 / (s * c1), Z_probe)
        return Z_first / (r1 + Z_first)

    r2 = circuits[circuit]["R2"] * R_factor
    c2 = circuits[circuit]["C2"] * C_factor
    Z_out = parallel(1 / (s * c2), Z_probe)
    Z_mid = parallel(1 / (s * c1), r2 + Z_out)
    first_stage = Z_mid / (r1 + Z_mid)
    second_stage = Z_out / (r2 + Z_out)
    return first_stage * second_stage


def parallel(Z_a, Z_b):
    return Z_a * Z_b / (Z_a + Z_b)


# ---------------------------------------------------------------------------
# Saving tables and figures
# ---------------------------------------------------------------------------
def save_table(file_name, rows):
    """Save a list of dictionaries as a CSV file in the results folder."""
    columns = list(rows[0].keys())
    with open(result_folder / file_name, "w") as f:
        f.write(",".join(columns) + "\n")
        for row in rows:
            values = []
            for column in columns:
                value = row[column]
                if isinstance(value, float):
                    values.append(f"{value:.5g}")
                else:
                    values.append(str(value))
            f.write(",".join(values) + "\n")
    print("Saved table: ", result_folder / file_name)


def save_figure(fig, file_name):
    fig.savefig(figure_folder / file_name, dpi=300)
    print("Saved figure:", figure_folder / file_name)


def use_plot_style():
    """One calm style for all figures."""
    plt.rcParams.update({
        "font.size": 9,
        "axes.titlesize": 10,
        "axes.labelsize": 9,
        "legend.fontsize": 8,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linewidth": 0.6,
        "legend.frameon": False,
        "lines.linewidth": 1.6,
        "lines.markersize": 5,
        "figure.dpi": 100,
    })
