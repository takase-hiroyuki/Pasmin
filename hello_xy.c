#include <stdio.h>
#include <stdbool.h>

static void gotoxy(int x, int y) {
    printf("\x1b[%d;%dH", y + 1, x + 1);
}

int main(void) {
    gotoxy(10, 3);
    putchar(65);
    gotoxy(0, 5);
    return 0;
}
