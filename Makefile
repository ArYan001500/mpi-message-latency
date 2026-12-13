MPICC ?= mpicc
CFLAGS ?= -O3 -std=c11 -Wall -Wextra
.PHONY: all check

all: build/latency

build/latency: latency.c | build
	$(MPICC) $(CFLAGS) $< -o $@

check: all
	python3 check.py

build:
	mkdir -p $@
