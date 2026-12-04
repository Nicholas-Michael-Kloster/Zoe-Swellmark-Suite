CC = /usr/bin/gcc
CXX = /usr/bin/g++
RUSTC = /home/cowboy/.cargo/bin/rustc
PYTHON = /home/cowboy/security-tools/bin/python3
PYTEST = /home/cowboy/security-tools/bin/pytest

CFLAGS = -std=c99 -Wall -Wextra -Werror -O2
CXXFLAGS = -std=c++17 -Wall -Wextra -Werror -O2
RUSTFLAGS = --edition 2021

C99_HDRS = c99/include/zoe_edge.h
C99_CORE = c99/src/zoe_edge.c
CPP17_HDRS = cpp17/include/zoe_edge.hpp
CPP17_CORE = cpp17/src/zoe_edge.cpp
RUST_LIB_SRCS = rust/src/lib.rs $(wildcard rust/src/*.rs)

TARGETS = \
	c99/zoe_edge_cli \
	c99/autocon \
	cpp17/zoe_edge_cli \
	rust/libzoe_edge.rlib \
	rust/zoe_edge_cli \
	rust/zoe_edge_tests

.PHONY: all test clean

all: $(TARGETS)

c99/zoe_edge_cli: $(C99_CORE) c99/src/zoe_edge_cli.c $(C99_HDRS)
	$(CC) $(CFLAGS) -Ic99/include $(C99_CORE) c99/src/zoe_edge_cli.c -o $@ -lm

c99/autocon: $(C99_CORE) c99/src/autocon_main.c $(C99_HDRS)
	$(CC) $(CFLAGS) -Ic99/include $(C99_CORE) c99/src/autocon_main.c -o $@ -lm

cpp17/zoe_edge_cli: $(CPP17_CORE) cpp17/src/zoe_edge_cli.cpp $(CPP17_HDRS)
	$(CXX) $(CXXFLAGS) -Icpp17/include $(CPP17_CORE) cpp17/src/zoe_edge_cli.cpp -o $@ -lm

rust/libzoe_edge.rlib: $(RUST_LIB_SRCS)
	$(RUSTC) $(RUSTFLAGS) --crate-type rlib --crate-name zoe_edge -O rust/src/lib.rs -o $@

rust/zoe_edge_cli: rust/src/bin/zoe_edge_cli.rs rust/libzoe_edge.rlib
	$(RUSTC) $(RUSTFLAGS) --extern zoe_edge=rust/libzoe_edge.rlib -O rust/src/bin/zoe_edge_cli.rs -o $@

rust/zoe_edge_tests: $(RUST_LIB_SRCS)
	$(RUSTC) $(RUSTFLAGS) --test rust/src/lib.rs -o $@

test: all
	./rust/zoe_edge_tests
	PYTHONPATH=python $(PYTEST) -v tests/

clean:
	rm -f $(TARGETS) c99/*.o cpp17/*.o
	rm -rf rust/target .pytest_cache __pycache__ python/zoe_edge_stack/__pycache__ tests/__pycache__
