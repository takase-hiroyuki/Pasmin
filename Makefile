CC = cc
CFLAGS = -std=c99 -O2 -Wall -Wextra
PYTHON = python3

.PHONY: all test regress selfhost clean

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

selfhost:
	@echo "=== selfhost: bootstrap gen1 ==="
	$(PYTHON) pas2c_stage10.py < lexer_step5.pmin > /tmp/self_lexer_12.c
	$(CC) $(CFLAGS) -o /tmp/self_lexer_12 /tmp/self_lexer_12.c
	$(PYTHON) pas2c_stage10.py < parser_step12.pmin > /tmp/parser_step12.c
	$(CC) $(CFLAGS) -o /tmp/parser_step12 /tmp/parser_step12.c
	@echo "=== selfhost: gen1 -> gen2 ==="
	/tmp/self_lexer_12 < lexer_step5.pmin > /tmp/self_lexer_tokens.txt
	/tmp/self_lexer_12 < parser_step12.pmin > /tmp/parser_step12_tokens.txt
	/tmp/parser_step12 < /tmp/parser_step12_tokens.txt > /tmp/parser_step12_gen.c
	@! grep -n '^ERR:' /tmp/parser_step12_gen.c
	$(CC) $(CFLAGS) -o /tmp/parser_step12_gen /tmp/parser_step12_gen.c
	@echo "=== selfhost: fixed-point diff ==="
	/tmp/parser_step12_gen < /tmp/parser_step12_tokens.txt > /tmp/parser_step12_gen2.c
	diff -u /tmp/parser_step12_gen.c /tmp/parser_step12_gen2.c
	/tmp/parser_step12 < /tmp/self_lexer_tokens.txt > /tmp/self_lexer_12_gen1.c
	/tmp/parser_step12_gen < /tmp/self_lexer_tokens.txt > /tmp/self_lexer_12_gen2.c
	diff -u /tmp/self_lexer_12_gen1.c /tmp/self_lexer_12_gen2.c
	@echo "PASS: selfhost fixed-point"
