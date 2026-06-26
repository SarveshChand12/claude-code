#include "keyboard.h"
#include "isr.h"
#include "vga.h"

/* US keyboard scancode-to-ASCII (unshifted, shifted) */
static const char sc_ascii[128] = {
    0,   27,  '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', '=', '\b',
    '\t','q',  'w', 'e', 'r', 't', 'y', 'u', 'i', 'o', 'p', '[', ']', '\n',
    0,   'a',  's', 'd', 'f', 'g', 'h', 'j', 'k', 'l', ';', '\'', '`',
    0,   '\\', 'z', 'x', 'c', 'v', 'b', 'n', 'm', ',', '.', '/', 0,
    '*', 0,   ' ',
};

static const char sc_ascii_shift[128] = {
    0,   27,  '!', '@', '#', '$', '%', '^', '&', '*', '(', ')', '_', '+', '\b',
    '\t','Q',  'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P', '{', '}', '\n',
    0,   'A',  'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', ':', '"', '~',
    0,   '|',  'Z', 'X', 'C', 'V', 'B', 'N', 'M', '<', '>', '?', 0,
    '*', 0,   ' ',
};

static char   kb_buf[KEY_BUFFER_SIZE];
static int    kb_head = 0;
static int    kb_tail = 0;
static int    shift   = 0;
static int    caps    = 0;

static void kb_callback(registers_t *regs) {
    (void)regs;
    uint8_t sc;
    __asm__ volatile("inb %1, %0" : "=a"(sc) : "Nd"((uint16_t)0x60));

    if (sc & 0x80) {
        /* Key release */
        sc &= 0x7F;
        if (sc == 0x2A || sc == 0x36) shift = 0;
        return;
    }

    if (sc == 0x2A || sc == 0x36) { shift = 1; return; }
    if (sc == 0x3A) { caps = !caps; return; }  /* Caps Lock */
    if (sc == 0x01) return;                     /* Escape - ignore */

    char c = 0;
    if (sc < 128) {
        if (shift)
            c = sc_ascii_shift[sc];
        else
            c = sc_ascii[sc];

        /* Apply caps lock to letters */
        if (caps && c >= 'a' && c <= 'z') c -= 32;
        if (caps && c >= 'A' && c <= 'Z') c += 32;
    }

    if (c) {
        int next = (kb_head + 1) % KEY_BUFFER_SIZE;
        if (next != kb_tail) {
            kb_buf[kb_head] = c;
            kb_head = next;
        }
    }
}

void keyboard_init(void) {
    irq_install_handler(1, kb_callback);
}

int keyboard_has_char(void) {
    return kb_head != kb_tail;
}

char keyboard_getchar(void) {
    while (kb_head == kb_tail)
        __asm__ volatile("hlt");
    char c = kb_buf[kb_tail];
    kb_tail = (kb_tail + 1) % KEY_BUFFER_SIZE;
    return c;
}
