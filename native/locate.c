#include "locate.h"
#include <string.h>

size_t first_match(const char *data, size_t n, const char *key, size_t k) {
    if (!k || k > n) return n;
    for (size_t i = 0; i <= n - k; ++i)
        if (data[i] == key[0] && memcmp(data+i, key, k) == 0) return i;
    return n;
}
