"""Measure ping-pong and three rings on an existing Open MPI allocation."""
import argparse
import csv
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

SIZES = [1, 256, 512] + [2**k for k in range(10, 19)]
PLACEMENT = {2: (1, 1, 0), 4: (2, 1, 1), 8: (3, 3, 2), 16: (6, 5, 5)}


def measure(hosts, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work, output.open("x", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(["ranks", "bytes", "trial", "count", "seconds"])
        for ranks, slots in PLACEMENT.items():
            hostfile = Path(work) / "hosts"
            hostfile.write_text("".join(
                f"{host} slots={n} max_slots={n}\n"
                for host, n in zip(hosts, slots) if n
            ))
            cmd = ["mpiexec", "--hostfile", str(hostfile), "-n", str(ranks),
                   "--map-by", "slot", "--rank-by", "slot", "--nooversubscribe"]
            if ranks == 16:
                cmd.extend(["--bind-to", "hwthread", "--use-hwthread-cpus"])
            else:
                cmd.extend(["--bind-to", "core"])
            cmd.extend(["./build/latency", "64", *map(str, SIZES)])
            for trial in range(1, 4):
                text = subprocess.check_output(cmd, timeout=300, text=True)
                rows = [dict(p.split("=") for p in line.split()[1:])
                        for line in text.splitlines() if line.startswith("RESULT ")]
                if [int(r["bytes"]) for r in rows] != SIZES:
                    raise ValueError("Incomplete payload sweep")
                for row in rows:
                    writer.writerow([ranks, row["bytes"], trial, 64, row["seconds"]])
                fp.flush()
                print(f"{ranks} ranks, trial {trial} complete", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hosts", nargs=3, required=True, metavar="NODE")
    parser.add_argument("--output", type=Path, default=Path("runs/trials.csv"))
    args = parser.parse_args()
    if len(set(args.hosts)) != 3 or any(len(h.split()) != 1 for h in args.hosts):
        parser.error("Provide three distinct host names in rank order.")
    measure(args.hosts, args.output)
