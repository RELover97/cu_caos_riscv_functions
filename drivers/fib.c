#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
long long fib(long long n);
int main(int argc, char **argv) {
    long long n = 5;
    if (argc > 2) return 2;
    if (argc == 2) {
        char *end;
        errno = 0;
        n = strtoll(argv[1], &end, 10);
        if (errno || end == argv[1] || *end) return 2;
    }
    if (n < 0 || n > 35) { fputs("demo range: 0..35\n", stderr); return 2; }
    printf("%lld\n", fib(n));
    return 0;
}
