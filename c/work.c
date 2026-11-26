#include <stdio.h>
#include <string.h>

void work(void) {
  long long a, b;
  if (scanf("%lld %lld", &a, &b) != 2)
    return;
  /* On the RV64 Linux target long long is 64-bit two's complement.
     Use unsigned arithmetic to match SUB even outside signed range. */
  _Static_assert(sizeof(long long) == 8, "64-bit long long required");

  unsigned long long bits = (unsigned long long)a - (unsigned long long)b;
  long long result;
  memcpy(&result, &bits, sizeof(result));
  printf("%lld\n", result);
}
