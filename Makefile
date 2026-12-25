CC = cc
CFLAGS = -std=c99 -O2 -Wall -Wextra
PYTHON = python3

.PHONY: all test regress clean

all: hello_xy loop_demo

hello_xy: hello_xy.c
	$(CC) $(CFLAGS) -o hello_xy hello_xy.c

loop_demo: loop_demo.c
	$(CC) $(CFLAGS) -o loop_demo loop_demo.c

regress: all
	@echo "=== regress: hello_xy ==="
	@./hello_xy | diff -u tests/expected_hello_xy.txt -
	@echo "PASS: hello_xy"
	@echo "=== regress: loop_demo ==="
	@./loop_demo | diff -u tests/expected_loop_demo.txt -
	@echo "PASS: loop_demo"

test: regress
	@for f in tests/test_stage*.py; do \
		echo "=== $$f ==="; \
		PYTHONPATH=. $(PYTHON) $$f || exit 1; \
	done

clean:
	rm -f hello_xy loop_demo
