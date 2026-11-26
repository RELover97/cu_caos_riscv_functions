/* n >= 0; exact for n <= 92, naive recursion is slow. */

long long fib(long long n) {
    if (n <= 1) return n;
    long long left = fib(n - 1);
    long long right = fib(n - 2);
    return left + right;
}
