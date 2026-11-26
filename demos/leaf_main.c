#include <stdio.h>

extern long add_two(long, long);

int main(void) { printf("%ld\n", add_two(19, 23)); }
