# MPI ping-pong and ring latency

This project was part of the **Parallel Processing** course taught by **Prof. Massoud Reza Hashemi** at **Isfahan University of Technology (IUT)**. All reported benchmarks ran on the university's computing cluster.

How much time does a message spend making one trip around a ring? For a 1,024-byte message, the median rose from **671.714 µs** at four ranks to **706.563 µs** at sixteen. Both rings crossed a node boundary three times. Increasing the rank count added hops within the nodes.

![Estimated one-way time for two ranks and full circuit time for three ring sizes](data/cluster-latency.png)

## Try it locally

The examples use Linux, Make, Open MPI, a C11 compiler and Python 3.9 or later. Run as a regular user.

```sh
make check
mpiexec -n 2 ./build/latency 64 1 256 512 1024
mpiexec --oversubscribe -n 4 ./build/latency 64 1024
python3 results.py
```

The first argument after the executable is the number of timed cycles. Each remaining argument is a payload size in bytes. The local check exercises all four rank counts and allows oversubscription. Use the cluster configuration below for timing comparisons.

## Reading the output

In [latency.c](latency.c), rank zero sends first. Each other rank receives from its predecessor and forwards the payload to its successor. The next cycle starts after the previous payload returns. Rank zero checks the returned bytes after timing.

The program warms up with 32 cycles, synchronizes the ranks and times `M` cycles on rank zero. The `seconds` field holds the **total** time `T` for that batch. Only one clock enters the calculation.

| Measurement | Calculation | Interpretation |
| --- | --- | --- |
| Ping-pong | `T / (2M)` | Mean time per transfer over both directions |
| Full ring | `T / M` | Time to visit every rank and return to rank zero |
| Mean ring hop | `T / (N M)` | Average over all N links in the ring |

A two-rank exchange cannot separate the send and return delays. Its estimate for 1,024 bytes was 226.958 µs. The ring measurements include the entire trip back to rank zero.

## Repeat the cluster sweep

The measurements used three nodes with four physical cores and eight hardware threads each, GCC 11.4 and Open MPI 4.1.2. Contiguous ranks shared a node. The last row uses separate hardware threads because sixteen ranks exceed the twelve physical cores available.

| Ranks | First node | Second node | Third node | Binding |
| ---: | ---: | ---: | ---: | --- |
| 2 | 1 | 1 | 0 | core |
| 4 | 2 | 1 | 1 | core |
| 8 | 3 | 3 | 2 | core |
| 16 | 6 | 5 | 5 | hardware thread |

Replace the three example names with hosts in your allocation. Run from a shared working directory or copy the build to the same path on each host. [benchmark.py](benchmark.py) writes a temporary hostfile for each layout.

```sh
make
python3 benchmark.py --hosts node-a node-b node-c --output runs/sample.csv
python3 results.py runs/sample.csv
```

The sweep covers twelve payload sizes from 1 byte to 256 KiB. Each launch tests all twelve sizes with 64 timed cycles per size. Three launches for each of four rank counts give [144 measurements](data/trials.csv). The plot shows the median and range across those launches. Run [results.py](results.py) without arguments to recompute the table from the archived data.
