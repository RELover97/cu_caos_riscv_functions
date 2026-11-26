#include <stdio.h>
extern long outer(long);
int main(void) { printf("%ld\n", outer(20)); }
