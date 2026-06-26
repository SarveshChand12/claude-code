#include "vga.h"
#include "gdt.h"
#include "idt.h"
#include "isr.h"
#include "timer.h"
#include "keyboard.h"
#include "string.h"
#include "../shell/shell.h"

#define MULTIBOOT_MAGIC 0x2BADB002

/* Multiboot info struct (partial) */
typedef struct {
    uint32_t flags;
    uint32_t mem_lower;
    uint32_t mem_upper;
    /* ... more fields we don't use */
} multiboot_info_t;

extern void shell_set_meminfo(uint32_t lower, uint32_t upper);

static void print_banner(void) {
    vga_set_color(VGA_LIGHT_CYAN, VGA_BLACK);
    vga_puts("  _   _       _      ____  ____  \n");
    vga_puts(" | | | |_ __ (_)_  _/ __ \\/ ___| \n");
    vga_puts(" | | | | '_ \\| \\ \\/ / |  | \\__  \\\n");
    vga_puts(" | |_| | | | | |>  <| |__| /__/ /\n");
    vga_puts("  \\___/|_| |_|_/_/\\_\\\\____/|____/ \n");
    vga_set_color(VGA_YELLOW, VGA_BLACK);
    vga_puts("         A simple Unix-like OS\n");
    vga_set_color(VGA_DARK_GREY, VGA_BLACK);
    vga_puts("  ==============================\n\n");
}

static void boot_log(const char *msg) {
    vga_set_color(VGA_GREEN, VGA_BLACK);
    vga_puts("  [ OK ] ");
    vga_set_color(VGA_LIGHT_GREY, VGA_BLACK);
    vga_puts(msg);
    vga_putchar('\n');
}

void kernel_main(uint32_t magic, multiboot_info_t *mbi) {
    vga_init();
    print_banner();

    vga_set_color(VGA_LIGHT_GREY, VGA_BLACK);
    vga_puts("Booting UnixOS v1.0.0...\n\n");

    /* Verify multiboot magic */
    if (magic != MULTIBOOT_MAGIC) {
        vga_set_color(VGA_LIGHT_RED, VGA_BLACK);
        vga_puts("  [FAIL] Invalid multiboot magic number!\n");
        for (;;) __asm__ volatile("hlt");
    }

    /* Initialize subsystems */
    gdt_init();
    boot_log("Global Descriptor Table (GDT) installed");

    idt_init();
    boot_log("Interrupt Descriptor Table (IDT) installed");

    timer_init(100);  /* 100 Hz timer */
    boot_log("PIT timer initialized at 100 Hz");

    keyboard_init();
    boot_log("PS/2 keyboard driver loaded");

    /* Extract memory info from multiboot */
    uint32_t mem_lower = 0, mem_upper = 0;
    if (mbi && (mbi->flags & 0x01)) {
        mem_lower = mbi->mem_lower;
        mem_upper = mbi->mem_upper;
        vga_set_color(VGA_GREEN, VGA_BLACK);
        vga_puts("  [ OK ] ");
        vga_set_color(VGA_LIGHT_GREY, VGA_BLACK);
        vga_printf("Memory: %u KB lower, %u MB upper\n",
                   mem_lower, mem_upper / 1024);
    }
    shell_set_meminfo(mem_lower, mem_upper);

    /* Enable hardware interrupts */
    __asm__ volatile("sti");
    boot_log("Interrupts enabled");

    vga_putchar('\n');
    vga_set_color(VGA_LIGHT_GREEN, VGA_BLACK);
    vga_puts("  System ready! Type 'help' for available commands.\n\n");
    vga_set_color(VGA_LIGHT_GREY, VGA_BLACK);

    shell_run();

    /* Should never reach here */
    for (;;) __asm__ volatile("cli; hlt");
}
