#!/usr/bin/env -S uv run
"""
Frequency sweep measurement script
Instruments:
  - SDG2122X  : function generator (VISA)
  - SDM3065X x2: multimeters (VISA)

Dependencies: pip install pyvisa pyvisa-py numpy matplotlib
"""

import time
import numpy as np
import matplotlib.pyplot as plt
import pyvisa

# ─────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────

# VISA resource strings — Ethernet (VXI-11)
# Format : "TCPIP0::<ip>::INSTR"
# L'IP de chaque appareil se configure dans son menu : Utility > I/O > LAN
GENERATOR_ADDR  = "TCPIP0::192.168.1.10::INSTR"   # SDG2122X
METER1_ADDR     = "TCPIP0::192.168.1.11::INSTR"   # SDM3065X #1
METER2_ADDR     = "TCPIP0::192.168.1.12::INSTR"   # SDM3065X #2

# Sweep parameters
FREQ_START  = 100        # Hz
FREQ_STOP   = 100_000    # Hz
NBR_PTS     = 50         # number of frequency points
LOG_SWEEP   = True       # True = logarithmic spacing, False = linear

# Generator output channel & signal settings
GEN_CHANNEL     = 1
GEN_AMPLITUDE   = 3
GEN_OFFSET      = 1.5
GEN_WAVEFORM    = "SQUARE"

# Measurement type for the multimeters: "AC" or "DC"
CURRENT_TYPE    = "AC"

# Settling time after changing frequency (seconds)
SETTLE_TIME = 0.5

# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────

def configure_meter(inst, current_type: str) -> None:
    """Put a SDM3065X into current measurement mode."""
    inst.write(f":CONF:CURR:{current_type}")
    inst.write(":TRIG:SOUR IMM")
    inst.write(":TRIG:COUN 1")

def read_current(inst) -> float:
    """Trigger a single measurement and return the value in Amperes."""
    return float(inst.query(":READ?").strip())

def set_frequency(gen, channel: int, freq: float) -> None:
    """Set the frequency on an SDG2122X channel (BSWV command)."""
    gen.write(f"C{channel}:BSWV FRQ,{freq}")

def setup_generator(gen, channel: int, waveform: str,
                    amplitude: float, offset: float, freq: float) -> None:
    """Full channel setup + output enable."""
    gen.write(
        f"C{channel}:BSWV WVTP,{waveform},"
        f"FRQ,{freq},"
        f"AMP,{amplitude},"
        f"OFST,{offset}"
    )
    gen.write(f"C{channel}:OUTP ON")

# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────

def main():
    rm = pyvisa.ResourceManager()

    print("Connecting to instruments…")
    gen   = rm.open_resource(GENERATOR_ADDR)
    dmm1  = rm.open_resource(METER1_ADDR)
    dmm2  = rm.open_resource(METER2_ADDR)

    # Basic VISA timeouts (ms)
    for inst in (gen, dmm1, dmm2):
        inst.timeout = 5000

    print(f"  Generator : {gen.query('*IDN?').strip()}")
    print(f"  Meter 1   : {dmm1.query('*IDN?').strip()}")
    print(f"  Meter 2   : {dmm2.query('*IDN?').strip()}")

    # Build frequency array
    if LOG_SWEEP:
        freqs = np.logspace(np.log10(FREQ_START), np.log10(FREQ_STOP), NBR_PTS)
    else:
        freqs = np.linspace(FREQ_START, FREQ_STOP, NBR_PTS)

    # Configure meters
    configure_meter(dmm1, CURRENT_TYPE)
    configure_meter(dmm2, CURRENT_TYPE)

    # Initial generator setup
    setup_generator(gen, GEN_CHANNEL, GEN_WAVEFORM,
                    GEN_AMPLITUDE, GEN_OFFSET, freqs[0])
    time.sleep(SETTLE_TIME)

    # ── Sweep ──
    i1_data = np.zeros(NBR_PTS)
    i2_data = np.zeros(NBR_PTS)

    print(f"\nStarting sweep: {FREQ_START} Hz → {FREQ_STOP} Hz, {NBR_PTS} pts "
          f"({'log' if LOG_SWEEP else 'linear'})\n")
    print(f"{'#':>4}  {'Freq (Hz)':>12}  {'I1 (A)':>12}  {'I2 (A)':>12}  {'I2/I1':>10}")
    print("─" * 58)

    for idx, freq in enumerate(freqs):
        set_frequency(gen, GEN_CHANNEL, freq)
        time.sleep(SETTLE_TIME)

        i1 = read_current(dmm1)
        i2 = read_current(dmm2)

        i1_data[idx] = i1
        i2_data[idx] = i2

        ratio = i2 / i1 if i1 != 0 else float("nan")
        print(f"{idx+1:>4}  {freq:>12.2f}  {i1:>12.4e}  {i2:>12.4e}  {ratio:>10.4f}")

    # Turn off generator output
    gen.write(f"C{GEN_CHANNEL}:OUTP OFF")
    print("\nSweep complete. Generator output OFF.")

    # Close instruments
    for inst in (gen, dmm1, dmm2):
        inst.close()

    # ── Plot ──
    ratio_data = i2_data / np.where(i1_data != 0, i1_data, np.nan)

    fig, axes = plt.subplots(2, 1, figsize=(10, 8), sharex=True)
    fig.suptitle(
        f"Frequency sweep  [{FREQ_START} Hz – {FREQ_STOP} Hz, {NBR_PTS} pts]",
        fontsize=13
    )

    # — Current vs frequency —
    ax1 = axes[0]
    ax1.plot(freqs, np.abs(i1_data) * 1e3, label="I1", marker="o", markersize=3)
    ax1.plot(freqs, np.abs(i2_data) * 1e3, label="I2", marker="s", markersize=3)
    ax1.set_ylabel("Current (mA)")
    ax1.set_title("Currents vs Frequency")
    ax1.legend()
    ax1.grid(True, which="both", linestyle="--", alpha=0.5)
    if LOG_SWEEP:
        ax1.set_xscale("log")

    # — Ratio I2/I1 vs frequency —
    ax2 = axes[1]
    ax2.plot(freqs, ratio_data, color="tab:green", marker="D", markersize=3)
    ax2.set_ylabel("I2 / I1")
    ax2.set_xlabel("Frequency (Hz)")
    ax2.set_title("Current ratio I2/I1 vs Frequency")
    ax2.grid(True, which="both", linestyle="--", alpha=0.5)
    if LOG_SWEEP:
        ax2.set_xscale("log")

    plt.tight_layout()
    plt.savefig("frequency_sweep_results.png", dpi=150)
    print("Plot saved to frequency_sweep_results.png")
    plt.show()


if __name__ == "__main__":
    main()
