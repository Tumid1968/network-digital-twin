"""OPTIONAL comparison with QSim (the TP 2 executable), kept separate from the Python results.

Usage: .\\.venv\\Scripts\\python.exe compare_qsim.py [path\\to\\Qsim.exe]

WARNING: a new run OVERWRITES results_sprint1/qsim/ with new, non-reproducible values.
The Sprint 1 QSim records (run of 2026-12-10, 15:51) are preserved byte for byte in
provenance/original_outputs/resultats/qsim/ and as English-header copies in
results_sprint1/qsim/ (see MIGRATION.md).

- The executable is COPIED to results_sprint1/qsim/work: nothing is written to C:\\sim
  (QSim writes a "tracefile" into its working directory).
- QSim accepts no seed. Observation made during Sprint 1: two launches within the same
  second give identical output, launches in different seconds give different output.
  Launches are therefore spaced by at least 1.1 s and any duplicated output is flagged.
  QSim results are not exactly reproducible.
- QSim offers no warm-up: each run (presumably) starts from an empty system and covers
  the whole duration. Its internal code is unknown; only its output is read.
"""

import hashlib
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from simulator.aggregation import summarize, write_csv
from simulator.parameters import CAPACITY_BPS, MEAN_PACKET_SIZE_BITS, service_rate
from simulator.theory import md1, mm1

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "results_sprint1" / "qsim"
N_REP = 5
QSIM_QUEUE = 1_000_000            # 10^6, as in the lab sheet
MU = service_rate()

# (experiment, lambda, packet-size distribution, simulated duration)
PLAN = ([("A", 10.0, "p", d) for d in [10, 100, 1000, 10000]]
        + [("B", lam, "p", 10000) for lam in [1, 4, 7, 10, 13, 14, 15]]
        + [("constant size", 10.0, "c", 10000)])

PATTERNS = {
    "packets": r"pack (\d+)", "dropped_packets": r"drop (\d+)",
    "utilization": r"Utilization:\s*([\d.]+)", "mean_system_delay_s": r"Average Packet Delay:\s*([\d.]+)",
    "mean_number_in_system": r"# of packet in system:\s*([\d.]+)", "drop_rate": r"Packet Drop Rate:\s*([\d.]+)",
}


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(source_exe):
    source_exe = Path(source_exe)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    status = OUTPUT / "qsim_status.txt"
    if not source_exe.is_file():
        status.write_text(f"QSim not found: {source_exe}\n", encoding="utf-8")
        print(status.read_text(encoding="utf-8"))
        return 0

    work = OUTPUT / "work"
    work.mkdir(exist_ok=True)
    exe = work / "Qsim.exe"
    shutil.copy2(source_exe, exe)
    sha_before = _sha(source_exe)

    rows, log, seen_outputs = [], [], {}
    last_launch = 0.0
    for experiment, lam, dist, duration in PLAN:
        for r in range(N_REP):
            wait = 1.1 - (time.time() - last_launch)
            if wait > 0:
                time.sleep(wait)                       # new clock second
            args = [str(exe), f"{lam:g}", "p", str(CAPACITY_BPS), str(MEAN_PACKET_SIZE_BITS),
                    dist, str(QSIM_QUEUE), str(duration)]
            last_launch = time.time()
            timestamp = datetime.now().isoformat(timespec="milliseconds")
            try:
                proc = subprocess.run(args, cwd=work, capture_output=True, text=True, timeout=300)
            except (OSError, subprocess.TimeoutExpired) as error:
                status.write_text(f"QSim launch failed: {error!r}\n", encoding="utf-8")
                print(status.read_text(encoding="utf-8"))
                return 0
            command = "Qsim.exe " + " ".join(args[1:])
            log.append(f"### {timestamp}  {command}  (exit code {proc.returncode})\n"
                       f"{proc.stdout}{proc.stderr}\n")
            values = {k: re.search(p, proc.stdout) for k, p in PATTERNS.items()}
            if proc.returncode != 0 or not all(values.values()):
                status.write_text(f"Unexpected QSim output for '{command}':\n"
                                  f"{proc.stdout}\n{proc.stderr}\n", encoding="utf-8")
                print(status.read_text(encoding="utf-8"))
                return 0
            key = (experiment, lam, dist, duration)
            duplicate = proc.stdout in seen_outputs.get(key, [])
            seen_outputs.setdefault(key, []).append(proc.stdout)
            row = {"experiment": experiment, "arrival_rate_pps": lam, "packet_size_distribution": dist,
                   "duration_s": float(duration), "replication": r, "timestamp": timestamp,
                   "command": command}
            row.update({k: float(v.group(1)) for k, v in values.items()})
            row["mean_system_delay_ms"] = row["mean_system_delay_s"] * 1000
            row["output_identical_to_previous_run"] = duplicate
            rows.append(row)
            print(f"{command} -> W = {row['mean_system_delay_ms']:.1f} ms"
                  f"{'  [DUPLICATE]' if duplicate else ''}")

    (OUTPUT / "qsim_raw_output.txt").write_text("".join(log), encoding="utf-8")
    write_csv(OUTPUT / "qsim_raw.csv", rows)

    summary = []
    for experiment, lam, dist, duration in PLAN:
        g = [row for row in rows if (row["experiment"], row["arrival_rate_pps"], row["packet_size_distribution"],
                                     row["duration_s"]) == (experiment, lam, dist, float(duration))]
        th = (mm1 if dist == "p" else md1)(lam, MU)
        W = summarize([row["mean_system_delay_ms"] for row in g])
        u = summarize([row["utilization"] for row in g])
        L = summarize([row["mean_number_in_system"] for row in g])
        summary.append({
            "experiment": experiment, "arrival_rate_pps": lam, "packet_size_distribution": dist,
            "duration_s": duration, "n_runs": W["n"], "theoretical_model": "M/M/1" if dist == "p" else "M/D/1",
            "theoretical_delay_ms": th["W_s"] * 1000, "qsim_mean_delay_ms": W["mean"],
            "qsim_delay_std_ms": W["std"], "qsim_delay_ci95_ms": W["ci95"],
            "relative_error_pct": 100 * (W["mean"] / (th["W_s"] * 1000) - 1),
            "theoretical_utilization": th["rho"], "qsim_utilization_mean": u["mean"],
            "theoretical_mean_number_in_system": th["L"], "qsim_mean_number_in_system": L["mean"],
            "qsim_mean_number_in_system_std": L["std"],
            "total_dropped_packets": sum(row["dropped_packets"] for row in g),
            "duplicate_runs": sum(row["output_identical_to_previous_run"] for row in g),
        })
    write_csv(OUTPUT / "qsim_summary.csv", summary)
    unchanged = _sha(source_exe) == sha_before
    exe.unlink()                     # no copy of the binary is kept in the project
    status.write_text(
        f"QSim run on {datetime.now().isoformat(timespec='seconds')} from an isolated copy.\n"
        f"Source: {source_exe} (sha256 {sha_before}); source unchanged after the run: {unchanged}\n"
        f"{len(rows)} runs, {sum(row['output_identical_to_previous_run'] for row in rows)} duplicated output(s).\n",
        encoding="utf-8")
    print(status.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else r"C:\sim\Qsim.exe"))
