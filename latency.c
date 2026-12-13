/* Rank 0 times complete cycles. Two ranks implement ping-pong. */
#include <mpi.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static long positive(const char *text, long limit)
{
    char *end;
    errno = 0;
    long value = strtol(text, &end, 10);
    return errno || end == text || *end || value < 1 || value > limit ? 0 : value;
}

static void cycle(unsigned char *data, int bytes, int rank, int ranks)
{
    const int next = (rank + 1) % ranks;
    const int prev = (rank + ranks - 1) % ranks;
    if (rank == 0) {
        MPI_Send(data, bytes, MPI_BYTE, next, 0, MPI_COMM_WORLD);
        MPI_Recv(data, bytes, MPI_BYTE, prev, 0, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
    } else {
        MPI_Recv(data, bytes, MPI_BYTE, prev, 0, MPI_COMM_WORLD, MPI_STATUS_IGNORE);
        MPI_Send(data, bytes, MPI_BYTE, next, 0, MPI_COMM_WORLD);
    }
}

int main(int argc, char **argv)
{
    int rank, ranks;
    MPI_Init(&argc, &argv);
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &ranks);
    long count = argc > 1 ? positive(argv[1], 10000000) : 0;
    if (argc < 3 || !count || (ranks != 2 && ranks != 4 && ranks != 8 && ranks != 16)) {
        if (rank == 0) fprintf(stderr, "Usage: latency MESSAGE_COUNT SIZE_BYTES [SIZE_BYTES ...]; use 2, 4, 8 or 16 ranks\n");
        MPI_Finalize();
        return 2;
    }

    char host[MPI_MAX_PROCESSOR_NAME] = {0};
    int length;
    MPI_Get_processor_name(host, &length);
    char *hosts = rank == 0 ? calloc((size_t)ranks, sizeof(host)) : NULL;
    if (rank == 0 && !hosts) MPI_Abort(MPI_COMM_WORLD, 3);
    MPI_Gather(host, sizeof(host), MPI_CHAR, hosts, sizeof(host), MPI_CHAR, 0, MPI_COMM_WORLD);
    if (rank == 0) {
        for (int r = 0; r < ranks; ++r)
            printf("HOST rank=%d name=%s\n", r, hosts + r * sizeof(host));
        free(hosts);
    }

    for (int arg = 2; arg < argc; ++arg) {
        int bytes = (int)positive(argv[arg], 67108864);
        if (!bytes) MPI_Abort(MPI_COMM_WORLD, 2);
        unsigned char *data = malloc((size_t)bytes);
        if (!data) MPI_Abort(MPI_COMM_WORLD, 3);
        for (int i = 0; i < bytes; ++i) data[i] = (unsigned char)(rank == 0 ? (i % 251) + 1 : 0);

        for (int i = 0; i < 32; ++i) cycle(data, bytes, rank, ranks);
        MPI_Barrier(MPI_COMM_WORLD);
        double start = rank == 0 ? MPI_Wtime() : 0.0;
        for (long i = 0; i < count; ++i) cycle(data, bytes, rank, ranks);
        if (rank == 0) {
            double seconds = MPI_Wtime() - start;
            for (int i = 0; i < bytes; ++i)
                if (data[i] != (unsigned char)((i % 251) + 1)) MPI_Abort(MPI_COMM_WORLD, 4);
            printf("RESULT ranks=%d bytes=%d count=%ld seconds=%.17g tick=%.17g\n",
                   ranks, bytes, count, seconds, MPI_Wtick());
            fflush(stdout);
        }
        free(data);
    }
    MPI_Finalize();
    return 0;
}
