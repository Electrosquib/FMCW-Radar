"""Build the bookmarked PDF from KiCad and measured ngspice vectors."""

import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, Polygon
from pypdf import PdfReader, PdfWriter


HERE = Path(__file__).resolve().parent
EXPORTS = {
    "tune": [
        ("let tune_db = vdb(vco_ctl)", "tune_ac", "tune_db"),
        ("tran 20n 150u 0 20n", "tune_ramp", "v(dac1) v(vco_ctl)"),
    ],
    "rf": [
        ("let rx_rtn_db = -20*log10(mag(v(rx)-1))", "rf_ac",
         "lo_dbm pa_in_dbm tx_dbm rx_path_db rx_rtn_db"),
    ],
    "baseband": [
        ("let adc_db = vdb(adc_bb)", "bb_ac", "adc_db"),
        ("tran 25n 500u 0 25n", "bb_as_wired", "v(adc_bb)"),
        ("let probe_db = vdb(adc_bb)", "bb_probe_ac", "probe_db"),
        ("meas tran adc_settle_s", "bb_probe_tran", "v(adc_bb) v(settle_err)"),
    ],
    "power": [
        ("let src_ma = -i(vj3)*1000", "power", "v(v5) v(pa_5v) v(v33) v(v25) src_ma"),
    ],
    "clock": [
        ("let z_db = db(v(hse_in)-v(hse_out))", "clock", "z_db"),
    ],
}


def run_decks(temp, ngspice):
    shutil.copyfile(HERE / "analog.lib", temp / "analog.lib")
    data = {}
    for deck, exports in EXPORTS.items():
        path = temp / f"{deck}.cir"
        text = (HERE / path.name).read_text()
        text = text.replace(".control\n", ".control\nset wr_singlescale\nset numdgt=12\n")
        for marker, name, vectors in exports:
            pattern = rf"^{re.escape(marker)}[^\n]*"
            # The first identical transient is the as-wired case; the diagnostic has a unique measure.
            text, count = re.subn(
                pattern, lambda m: f"{m[0]}\nwrdata {name}.dat {vectors}", text,
                count=1, flags=re.MULTILINE,
            )
            if count != 1:
                raise ValueError(f"{deck}: missing export anchor {marker}")
        path.write_text(text)
        result = subprocess.run([*ngspice, "-n", "-b", path.name], cwd=temp, capture_output=True)
        log = (result.stdout + result.stderr).decode(errors="replace")
        if result.returncode or re.search(r"(?im)^(?:error|warning)\b|failed!", log):
            raise RuntimeError(f"{deck} failed:\n{log}")
        for _, name, vectors in exports:
            samples = np.loadtxt(temp / f"{name}.dat", ndmin=2)
            if (samples.shape[0] < 2 or samples.shape[1] != len(vectors.split()) + 1
                    or not np.isfinite(samples).all() or np.any(np.diff(samples[:, 0]) <= 0)):
                raise ValueError(f"{name}: invalid simulation vectors")
            data[name] = samples.T
    return data


def page(title, subtitle):
    fig, axes = plt.subplots(2, 2, figsize=(11.7, 8.3))
    fig.subplots_adjust(left=.09, right=.96, top=.79, bottom=.12, wspace=.34, hspace=.52)
    fig.text(.075, .959, "FMCW RADAR  /  ELECTRICAL SIMULATIONS", fontsize=10, color="#146d72",
             weight="bold", va="top")
    fig.text(.075, .915, title, fontsize=24, weight="bold", va="top", color="#15243b")
    fig.text(.075, .853, subtitle, fontsize=10, va="top", color="#394a60")
    fig.text(.075, .042, "ngspice 42   |   Nominal behavioral models, not hardware measurements",
             fontsize=9, color="#394a60")
    for ax in axes.flat:
        ax.grid(color="#dce5ee", linewidth=.7)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    return fig, axes.flat


def plots(path, data):
    plt.rcParams.update({"axes.prop_cycle": plt.cycler(color=["#087e83", "#b34c18", "#385cb0", "#883d88"]),
                         "legend.fontsize": 8, "font.size": 10, "lines.linewidth": 1.65,
                         "pdf.fonttype": 42})
    titles = ["01  Tuning and RF levels", "02  Mixer IF and ADC", "03  Power and HSE"]
    with PdfPages(path) as pdf:
        fig, (ramp, filt, tx, rx) = page(titles[0], "DAC1 and U8 tuning   •   U15 split to LO and TX   •   J2 to the mixer RF port")
        t, dac, vt = data["tune_ramp"]
        ramp.plot(t * 1e6, dac, label="DAC1")
        ramp.plot(t * 1e6, vt, label="VCO_CTL")
        ramp.set(title="DAC ramp and filtered tuning voltage", xlabel="Time (µs)", ylabel="Voltage (V)")
        ramp.legend()
        f, gain = data["tune_ac"]
        filt.semilogx(f / 1e3, gain)
        filt.axvline(30.85, color="#68798b", ls="--", label="−3 dB at 30.85 kHz")
        filt.set(title="DAC1 → VCO_CTL", xlabel="Frequency (kHz)", ylabel="Gain (dB)")
        filt.legend()
        f, lo, pa_in, pa_out, rx_gain, rx_rl = data["rf_ac"]
        for y, label in [(pa_out, "J1 TX load"), (lo, "Mixer LO"), (pa_in, "PA input")]:
            tx.plot(f / 1e9, y, label=label)
        tx.axhline(7, color="#68798b", ls="--", label="Mixer nominal LO drive")
        tx.set(title="RF levels with a +8 dBm VCO", xlabel="Frequency (GHz)", ylabel="Level (dBm)", ylim=(-4, 16))
        tx.legend(loc="center right")
        rx.plot(f / 1e9, rx_gain, label="J2 → mixer RF gain")
        rx.plot(f / 1e9, rx_rl, label="J2 model return loss")
        rx.set(title="Receive path and input match", xlabel="Frequency (GHz)", ylabel="Magnitude (dB)")
        rx.legend()
        pdf.savefig(fig)
        plt.close(fig)

        fig, (gains, wired, injected, settle) = page(
            titles[1], "As wired, C34 injects IF onto +2V5. The U3A probe is a separate diagnostic, not a PCB signal path.")
        for key, label in [("bb_ac", "Mixer RF → ADC (as wired)"), ("bb_probe_ac", "U3A+ → ADC (probe)")]:
            f, gain = data[key]
            gains.semilogx(f / 1e3, gain, label=label)
        gains.set(title="Gain from two different injection points", xlabel="Frequency (kHz)", ylabel="Gain (dB)")
        gains.legend()
        t0, adc0 = data["bb_as_wired"]
        window = (t0 >= 200e-6) & (t0 <= 500e-6)
        wired.plot(t0[window] * 1e6, (adc0[window] - adc0[window].mean()) * 1e3)
        wired.set(title="As wired: ADC ripple from 100 µV peak at mixer RF",
                  xlabel="Time (µs)", ylabel="ADC deviation from mean (mV)")
        t, adc, error = data["bb_probe_tran"]
        window = (t >= 200e-6) & (t <= 500e-6)
        injected.plot(t[window] * 1e6, adc[window])
        injected.set(title="Diagnostic: ADC with 1 mV peak at U3A+",
                     xlabel="Time (µs)", ylabel="ADC input (V)")
        window = (t >= 2.0005e-6) & (t <= 4.49e-6)
        settle.semilogy((t[window] - 2.0005e-6) * 1e6, error[window] * 1e3)
        settle.axhline(3.3 / 8192 * 1e3, color="#68798b", ls="--", label="½ LSB (12-bit, 3.3 V)")
        settle.set(title="ADC hold capacitor acquisition error", xlabel="Time after switch closes (µs)",
                   ylabel="Absolute error (mV)")
        settle.legend()
        pdf.savefig(fig)
        plt.close(fig)

        fig, (rails, falling, current, hse) = page(
            titles[2], "J3 supply dip and PA switching   •   Y1 passive impedance check (does not model oscillator startup)")
        t, v5, pa, v33, v25, ma = data["power"]
        for y, label in [(v5, "+5V"), (pa, "PA_5V"), (v33, "+3V3"), (v25, "+2V5")]:
            rails.plot(t * 1e3, y, label=label)
        rails.set(title="Power-up, input dip and PA disable", xlabel="Time (ms)", ylabel="Voltage (V)")
        rails.legend(ncol=2, loc="lower center")
        falling.plot((t - 8e-3) * 1e6, pa)
        falling.set(title="PA rail discharge after disable", xlabel="Time relative to PA_EN falling (µs)",
                    ylabel="PA_5V (V)", xlim=(-10, 180))
        current.plot(t * 1e3, ma)
        current.set(title="5 V input current after initial J3 ramp", xlabel="Time (ms)",
                    ylabel="Supply current (mA)", xlim=(.2, 9.5), ylim=(70, 215))
        f, z = data["clock"]
        hse.plot((f - 8e6) / 1e3, z)
        hse.axvline(0, color="#68798b", ls="--", label="8 MHz nominal")
        hse.set(title="Y1 port impedance with 12.5 pF effective load",
                xlabel="Frequency offset from 8 MHz (kHz)", ylabel="|Z| (dBΩ)")
        hse.legend()
        pdf.savefig(fig)
        plt.close(fig)
    return titles


def board_outlines(path):
    lib = HERE.parent / "footprints" / "FMCW_Radar.pretty"
    fig, axes = plt.subplots(3, 1, figsize=(11.7, 8.3))
    fig.subplots_adjust(top=.78, bottom=.09, hspace=.5)
    fig.text(.075, .92, "PCB mounting outlines", fontsize=24, weight="bold", color="#15243b")
    fig.text(.075, .87, "Footprint library previews • same scale • outlines shown separately from the radar PCB.",
             fontsize=11, color="#394a60")
    fig.text(.075, .045, "All options: 3 × 3 mm corner chamfers  |  Ø3.2 mm non-plated M3 clearance holes",
             fontsize=10, color="#394a60")
    for ax, (variant, label, count) in zip(axes, [
        ("30.5x30.5_M3", "Single: one 30.5 × 30.5 mm mounting pattern", 4),
        ("2x3_30.5mm_M3", "Six holes: two rows × three columns at 30.5 mm pitch", 6),
        ("Dual_30.5x30.5_M3", "Dual: two 30.5 × 30.5 mm patterns, 40 mm center-to-center", 8),
    ]):
        text = (lib / f"BoardOutline_{variant}.kicad_mod").read_text()
        # ponytail: read straight Edge.Cuts segments and circular NPTHs only; use a CAD export for curves.
        points = [tuple(map(float, p)) for p in re.findall(
            r'\(fp_line\s+\(start\s+([-\d.]+)\s+([-\d.]+)\).*?\(layer "Edge\.Cuts"\)', text, re.S)]
        holes = [tuple(map(float, h)) for h in re.findall(
            r'\bnp_thru_hole circle\s+\(at\s+([-\d.]+)\s+([-\d.]+)\b[^)]*\).*?\(drill\s+([\d.]+)\)', text, re.S)]
        if len(points) != 8 or len(holes) != count:
            raise ValueError(f"Unexpected geometry in {variant} board outline")
        ax.add_patch(Polygon(points, facecolor="#def0f1", edgecolor="#146d72", linewidth=1.8))
        for x, y, d in holes:
            ax.add_patch(Circle((x, y), d / 2, facecolor="white", edgecolor="#15243b", linewidth=1.2))
        xs, ys = zip(*points)
        ax.set_title(f"{max(xs)-min(xs):g} × {max(ys)-min(ys):g} mm board  |  {label}", fontsize=12)
        ax.set(xlim=(-43, 43), ylim=(22, -22), aspect="equal")
        ax.axis("off")
    fig.savefig(path)
    plt.close(fig)


def main():
    with TemporaryDirectory(prefix=".visual-", dir=HERE) as work:
        temp = Path(work)
        schematic, charts = temp / "schematic.pdf", temp / "plots.pdf"
        subprocess.run(
            ["kicad-cli", "sch", "export", "pdf", "--no-background-color", "--exclude-pdf-property-popups",
             "-o", str(schematic), "FMCW Radar.kicad_sch"], cwd=HERE.parent, check=True,
        )
        titles = plots(charts, run_decks(temp, sys.argv[1:] or ["ngspice"]))
        writer = PdfWriter()
        writer.append(charts, import_outline=False)
        for i, title in enumerate(titles):
            writer.add_outline_item(title, i)
        writer.append(schematic, outline_item="KiCad schematics", import_outline=False)
        outlines = temp / "outlines.pdf"
        board_outlines(outlines)
        writer.append(outlines, outline_item="PCB mounting outlines", import_outline=False)
        writer.add_metadata({"/Title": "FMCW Radar | Schematics and Signal Levels"})
        staged = temp / "report.pdf"
        writer.write(staged)
        if len(PdfReader(staged).pages) != len(titles) + len(PdfReader(schematic).pages) + 1:
            raise RuntimeError("Visual report is missing pages")
        output = HERE / "Schematics and Signal Levels.pdf"
        staged.replace(output)
        print(output)


if __name__ == "__main__":
    main()
