#pragma once
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
// Return the first byte offset or n if absent. Empty keys never match.
size_t first_match(const char *data, size_t n, const char *key, size_t k);
#ifdef __cplusplus
}
#endif
