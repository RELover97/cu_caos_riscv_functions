#include <stdio.h>
void count_digits(FILE *fin, FILE *fout);
/* No arguments: standard streams. Or two paths: actual input/output files. */
int main(int argc, char **argv) {
    if (argc == 1) {
        count_digits(stdin, stdout);
        return ferror(stdin) || ferror(stdout) || fflush(stdout) == EOF;
    }
    if (argc != 3) { fprintf(stderr, "usage: %s [input output]\n", argv[0]); return 2; }
    FILE *in = fopen(argv[1], "rb");
    if (!in) { perror(argv[1]); return 1; }
    FILE *out = fopen(argv[2], "wb");
    if (!out) { perror(argv[2]); fclose(in); return 1; }
    count_digits(in, out);
    int failed = ferror(in) || ferror(out);
    if (fclose(in) == EOF) failed = 1;
    if (fclose(out) == EOF) failed = 1;
    return failed;
}
