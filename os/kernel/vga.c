#include "vga.h"
#include "string.h"
#include <stdarg.h>

static uint16_t *const VGA_MEM = (uint16_t *)0xB8000;
static uint8_t  vga_col   = 0;
static uint8_t  vga_row   = 0;
static uint8_t  vga_color = 0;

static inline uint8_t make_color(vga_color_t fg, vga_color_t bg) {
    return fg | (bg << 4);
}

static inline uint16_t make_entry(char c, uint8_t color) {
    return (uint16_t)c | ((uint16_t)color << 8);
}

static void update_hw_cursor(void) {
    uint16_t pos = vga_row * VGA_WIDTH + vga_col;
    /* CRT controller port */
    __asm__ volatile("outb %0, %1" : : "a"((uint8_t)0x0F), "Nd"((uint16_t)0x3D4));
    __asm__ volatile("outb %0, %1" : : "a"((uint8_t)(pos & 0xFF)), "Nd"((uint16_t)0x3D5));
    __asm__ volatile("outb %0, %1" : : "a"((uint8_t)0x0E), "Nd"((uint16_t)0x3D4));
    __asm__ volatile("outb %0, %1" : : "a"((uint8_t)((pos >> 8) & 0xFF)), "Nd"((uint16_t)0x3D5));
}

static void scroll(void) {
    uint16_t blank = make_entry(' ', vga_color);
    /* Shift every row up by one */
    for (int row = 1; row < VGA_HEIGHT; row++)
        for (int col = 0; col < VGA_WIDTH; col++)
            VGA_MEM[(row-1)*VGA_WIDTH + col] = VGA_MEM[row*VGA_WIDTH + col];
    /* Clear last row */
    for (int col = 0; col < VGA_WIDTH; col++)
        VGA_MEM[(VGA_HEIGHT-1)*VGA_WIDTH + col] = blank;
    vga_row = VGA_HEIGHT - 1;
}

void vga_init(void) {
    vga_color = make_color(VGA_LIGHT_GREY, VGA_BLACK);
    vga_col = 0;
    vga_row = 0;
    vga_clear();
}

void vga_set_color(vga_color_t fg, vga_color_t bg) {
    vga_color = make_color(fg, bg);
}

vga_color_t vga_get_fg(void) { return vga_color & 0x0F; }
vga_color_t vga_get_bg(void) { return (vga_color >> 4) & 0x0F; }

void vga_clear(void) {
    uint16_t blank = make_entry(' ', vga_color);
    for (int i = 0; i < VGA_WIDTH * VGA_HEIGHT; i++)
        VGA_MEM[i] = blank;
    vga_col = 0;
    vga_row = 0;
    update_hw_cursor();
}

void vga_set_cursor(uint8_t x, uint8_t y) {
    vga_col = x < VGA_WIDTH  ? x : VGA_WIDTH  - 1;
    vga_row = y < VGA_HEIGHT ? y : VGA_HEIGHT - 1;
    update_hw_cursor();
}

uint8_t vga_get_col(void) { return vga_col; }
uint8_t vga_get_row(void) { return vga_row; }

void vga_putchar(char c) {
    if (c == '\n') {
        vga_col = 0;
        if (++vga_row >= VGA_HEIGHT) scroll();
    } else if (c == '\r') {
        vga_col = 0;
    } else if (c == '\t') {
        vga_col = (vga_col + 8) & ~7;
        if (vga_col >= VGA_WIDTH) {
            vga_col = 0;
            if (++vga_row >= VGA_HEIGHT) scroll();
        }
    } else if (c == '\b') {
        if (vga_col > 0) {
            vga_col--;
            VGA_MEM[vga_row * VGA_WIDTH + vga_col] = make_entry(' ', vga_color);
        }
    } else {
        VGA_MEM[vga_row * VGA_WIDTH + vga_col] = make_entry(c, vga_color);
        if (++vga_col >= VGA_WIDTH) {
            vga_col = 0;
            if (++vga_row >= VGA_HEIGHT) scroll();
        }
    }
    update_hw_cursor();
}

void vga_puts(const char *str) {
    while (*str) vga_putchar(*str++);
}

void vga_delete_last_char(void) {
    vga_putchar('\b');
}

void vga_printf(const char *fmt, ...) {
    va_list args;
    va_start(args, fmt);
    char buf[32];

    while (*fmt) {
        if (*fmt != '%') { vga_putchar(*fmt++); continue; }
        fmt++;
        switch (*fmt) {
            case 'd': {
                int v = va_arg(args, int);
                itoa(v, buf, 10);
                vga_puts(buf);
                break;
            }
            case 'u': {
                uint32_t v = va_arg(args, uint32_t);
                utoa(v, buf, 10);
                vga_puts(buf);
                break;
            }
            case 'x': {
                uint32_t v = va_arg(args, uint32_t);
                vga_puts("0x");
                utoa(v, buf, 16);
                vga_puts(buf);
                break;
            }
            case 'X': {
                uint32_t v = va_arg(args, uint32_t);
                utoa(v, buf, 16);
                vga_puts(buf);
                break;
            }
            case 's': {
                const char *s = va_arg(args, const char *);
                vga_puts(s ? s : "(null)");
                break;
            }
            case 'c': {
                char ch = (char)va_arg(args, int);
                vga_putchar(ch);
                break;
            }
            case '%':
                vga_putchar('%');
                break;
            default:
                vga_putchar('%');
                vga_putchar(*fmt);
                break;
        }
        fmt++;
    }
    va_end(args);
}
