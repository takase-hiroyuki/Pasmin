#include <stdio.h>
#include <stdbool.h>

static void gotoxy(int x, int y) {
    printf("\x1b[%d;%dH", y + 1, x + 1);
}

static int i;
static int sum;

int main(void) {
    sum = 0;
    for (i = 1; i <= 5; i++) {
        sum = (sum + i);
    }
    printf("%d", sum);
    putchar('\n');
    for (i = 5; i >= 1; i--) {
        printf("%d", i);
        putchar(32);
    }
    putchar('\n');
    do {
        sum = (sum - 5);
        printf("%d", sum);
        putchar('\n');
    } while (!((sum <= 0)));
    return 0;
}
