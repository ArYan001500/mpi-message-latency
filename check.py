"""Exercise each supported ring size, including the two-rank special case."""
import math
import subprocess


def check(ranks):
    sizes = [1, 256, 1024, 8192]
    output = subprocess.check_output(
        ["mpiexec", "--oversubscribe", "-n", str(ranks), "./build/latency",
         "3", *map(str, sizes)],
        timeout=90, text=True,
    )
    hosts = [int(s.split()[1].split("=")[1]) for s in output.splitlines()
             if s.startswith("HOST ")]
    assert hosts == list(range(ranks))
    results = [dict(p.split("=") for p in line.split()[1:])
               for line in output.splitlines() if line.startswith("RESULT ")]
    assert [int(r["bytes"]) for r in results] == sizes
    for row in results:
        assert int(row["ranks"]) == ranks and int(row["count"]) == 3
        assert 0 < float(row["seconds"]) < math.inf
    print(f"{ranks} ranks: {len(results)} payload sizes passed")


if __name__ == "__main__":
    for p in (2, 4, 8, 16):
        check(p)
