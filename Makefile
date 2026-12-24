CC = cc
CFLAGS = -std=c99 -O2 -Wall -Wextra

all: hello_xy

hello_xy: hello_xy.c
	$(CC) $(CFLAGS) -o hello_xy hello_xy.c

clean:
	rm -f hello_xy hello_xy.c