#include <stdio.h>
int data1[4] = {100, 200, 300, 400};
extern int * const dataptr;
int main(void) { for (int i=0;i<4;i++) printf("%d\n", dataptr[i]); }
