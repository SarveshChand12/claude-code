#include "string.h"

size_t strlen(const char *str) {
    size_t len = 0;
    while (str[len]) len++;
    return len;
}

int strcmp(const char *a, const char *b) {
    while (*a && *a == *b) { a++; b++; }
    return (unsigned char)*a - (unsigned char)*b;
}

int strncmp(const char *a, const char *b, size_t n) {
    while (n-- && *a && *a == *b) { a++; b++; }
    if (n == (size_t)-1) return 0;
    return (unsigned char)*a - (unsigned char)*b;
}

char *strcpy(char *dst, const char *src) {
    char *ret = dst;
    while ((*dst++ = *src++));
    return ret;
}

char *strncpy(char *dst, const char *src, size_t n) {
    char *ret = dst;
    while (n-- && (*dst++ = *src++));
    while (n-- > 0) *dst++ = '\0';
    return ret;
}

char *strcat(char *dst, const char *src) {
    char *ret = dst;
    while (*dst) dst++;
    while ((*dst++ = *src++));
    return ret;
}

char *strchr(const char *str, int c) {
    while (*str) {
        if (*str == (char)c) return (char *)str;
        str++;
    }
    return (c == 0) ? (char *)str : 0;
}

void *memset(void *ptr, int val, size_t size) {
    uint8_t *p = (uint8_t *)ptr;
    while (size--) *p++ = (uint8_t)val;
    return ptr;
}

void *memcpy(void *dst, const void *src, size_t size) {
    uint8_t *d = (uint8_t *)dst;
    const uint8_t *s = (const uint8_t *)src;
    while (size--) *d++ = *s++;
    return dst;
}

int memcmp(const void *a, const void *b, size_t n) {
    const uint8_t *pa = (const uint8_t *)a;
    const uint8_t *pb = (const uint8_t *)b;
    while (n--) {
        if (*pa != *pb) return *pa - *pb;
        pa++; pb++;
    }
    return 0;
}

void itoa(int value, char *buf, int base) {
    char tmp[32];
    int i = 0, neg = 0;
    if (value == 0) { buf[0] = '0'; buf[1] = '\0'; return; }
    if (base == 10 && value < 0) { neg = 1; value = -value; }
    while (value > 0) {
        int r = value % base;
        tmp[i++] = (r < 10) ? '0' + r : 'a' + r - 10;
        value /= base;
    }
    if (neg) tmp[i++] = '-';
    tmp[i] = '\0';
    int j = 0;
    while (i > 0) buf[j++] = tmp[--i];
    buf[j] = '\0';
}

void utoa(uint32_t value, char *buf, int base) {
    char tmp[32];
    int i = 0;
    if (value == 0) { buf[0] = '0'; buf[1] = '\0'; return; }
    while (value > 0) {
        int r = value % base;
        tmp[i++] = (r < 10) ? '0' + r : 'a' + r - 10;
        value /= base;
    }
    tmp[i] = '\0';
    int j = 0;
    while (i > 0) buf[j++] = tmp[--i];
    buf[j] = '\0';
}

int atoi(const char *str) {
    int result = 0, sign = 1;
    if (*str == '-') { sign = -1; str++; }
    while (*str >= '0' && *str <= '9') result = result * 10 + (*str++ - '0');
    return result * sign;
}
