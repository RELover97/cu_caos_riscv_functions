/* Compare compiler-generated prologue with and without a frame pointer. */
__attribute__((noinline)) long leaf(long x) { return x + 1; }
__attribute__((noinline)) long outer(long x) { return leaf(x) + x; }
int main(void) { return outer(20) != 41; }
