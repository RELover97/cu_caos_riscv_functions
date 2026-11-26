#include <stdio.h>

void count_digits(FILE *fin, FILE *fout) {
    unsigned long long count = 0;
    int ch;
    while ((ch = fgetc(fin)) != EOF) {
        if (ch >= '0' && ch <= '9') ++count;
    }
    fprintf(fout, "%llu\n", count);
}
