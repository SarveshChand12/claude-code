#include "shell.h"
#include "../kernel/vga.h"
#include "../kernel/keyboard.h"
#include "../kernel/timer.h"
#include "../kernel/string.h"

#define CMD_BUF_SIZE 256
#define MAX_ARGS     16
#define OS_NAME      "UnixOS"
#define OS_VERSION   "1.0.0"
#define HOSTNAME     "virtualbox"

static uint32_t mem_lower_kb = 0;
static uint32_t mem_upper_kb = 0;

void shell_init(void) { /* memory set from kernel */ }

void shell_set_meminfo(uint32_t lower, uint32_t upper) {
    mem_lower_kb = lower;
    mem_upper_kb = upper;
}

/* ---- Built-in commands ---- */

static void cmd_help(int argc, char **argv) {
    (void)argc; (void)argv;
    vga_set_color(VGA_LIGHT_CYAN, VGA_BLACK);
    vga_puts("Available commands:\n");
    vga_set_color(VGA_LIGHT_GREY, VGA_BLACK);
    vga_puts("  help               - Show this help message\n");
    vga_puts("  echo [text...]     - Print text to screen\n");
    vga_puts("  clear              - Clear the screen\n");
    vga_puts("  version            - Show OS version\n");
    vga_puts("  uptime             - Show system uptime\n");
    vga_puts("  meminfo            - Show memory information\n");
    vga_puts("  color <fg> <bg>    - Set terminal color (0-15)\n");
    vga_puts("  uname              - Print system information\n");
    vga_puts("  whoami             - Print current user\n");
    vga_puts("  hostname           - Print hostname\n");
    vga_puts("  reboot             - Reboot the system\n");
    vga_puts("  halt               - Halt the CPU\n");
    vga_puts("  ps                 - List processes (demo)\n");
    vga_puts("  cat <text>         - Display text (like echo)\n");
    vga_puts("  date               - Show system uptime as date\n");
}

static void cmd_echo(int argc, char **argv) {
    for (int i = 1; i < argc; i++) {
        vga_puts(argv[i]);
        if (i + 1 < argc) vga_putchar(' ');
    }
    vga_putchar('\n');
}

static void cmd_clear(int argc, char **argv) {
    (void)argc; (void)argv;
    vga_clear();
}

static void cmd_version(int argc, char **argv) {
    (void)argc; (void)argv;
    vga_set_color(VGA_LIGHT_GREEN, VGA_BLACK);
    vga_printf("%s version %s\n", OS_NAME, OS_VERSION);
    vga_set_color(VGA_LIGHT_GREY, VGA_BLACK);
    vga_puts("A simple Unix-like OS kernel\n");
    vga_puts("Architecture: x86 (32-bit protected mode)\n");
    vga_puts("Bootloader: GRUB2 (Multiboot)\n");
}

static void cmd_uptime(int argc, char **argv) {
    (void)argc; (void)argv;
    uint32_t ticks = timer_get_ticks();
    uint32_t seconds = ticks / 100;
    uint32_t minutes = seconds / 60;
    uint32_t hours   = minutes / 60;
    seconds %= 60;
    minutes %= 60;
    vga_printf("up %u hours, %u minutes, %u seconds  (%u ticks)\n",
               hours, minutes, seconds, ticks);
}

static void cmd_meminfo(int argc, char **argv) {
    (void)argc; (void)argv;
    uint32_t total_kb = mem_lower_kb + mem_upper_kb;
    vga_set_color(VGA_LIGHT_CYAN, VGA_BLACK);
    vga_puts("Memory Information:\n");
    vga_set_color(VGA_LIGHT_GREY, VGA_BLACK);
    vga_printf("  Lower memory:  %u KB\n", mem_lower_kb);
    vga_printf("  Upper memory:  %u KB  (%u MB)\n",
               mem_upper_kb, mem_upper_kb / 1024);
    vga_printf("  Total memory:  %u KB  (%u MB)\n",
               total_kb, total_kb / 1024);
    vga_printf("  Kernel region: 1 MB - ~2 MB (estimated)\n");
}

static void cmd_color(int argc, char **argv) {
    if (argc < 3) {
        vga_puts("Usage: color <fg 0-15> <bg 0-15>\n");
        return;
    }
    int fg = atoi(argv[1]);
    int bg = atoi(argv[2]);
    if (fg < 0 || fg > 15 || bg < 0 || bg > 15) {
        vga_puts("Colors must be 0-15\n");
        return;
    }
    vga_set_color((vga_color_t)fg, (vga_color_t)bg);
    vga_puts("Color changed.\n");
}

static void cmd_uname(int argc, char **argv) {
    (void)argc; (void)argv;
    vga_printf("%s %s x86 GNU/UnixOS\n", OS_NAME, OS_VERSION);
}

static void cmd_whoami(int argc, char **argv) {
    (void)argc; (void)argv;
    vga_puts("root\n");
}

static void cmd_hostname(int argc, char **argv) {
    (void)argc; (void)argv;
    vga_puts(HOSTNAME);
    vga_putchar('\n');
}

static void cmd_reboot(int argc, char **argv) {
    (void)argc; (void)argv;
    vga_puts("Rebooting...\n");
    /* Triple-fault via keyboard controller to force reset */
    uint8_t v;
    do {
        __asm__ volatile("inb %1, %0" : "=a"(v) : "Nd"((uint16_t)0x64));
    } while (v & 0x02);
    __asm__ volatile("outb %0, %1" : : "a"((uint8_t)0xFE), "Nd"((uint16_t)0x64));
    for (;;) __asm__ volatile("hlt");
}

static void cmd_halt(int argc, char **argv) {
    (void)argc; (void)argv;
    vga_set_color(VGA_YELLOW, VGA_BLACK);
    vga_puts("System halted. Safe to power off.\n");
    for (;;) __asm__ volatile("cli; hlt");
}

static void cmd_ps(int argc, char **argv) {
    (void)argc; (void)argv;
    vga_set_color(VGA_LIGHT_CYAN, VGA_BLACK);
    vga_puts("PID  STATE    NAME\n");
    vga_set_color(VGA_LIGHT_GREY, VGA_BLACK);
    vga_puts("  1  running  kernel\n");
    vga_puts("  2  running  shell\n");
}

static void cmd_date(int argc, char **argv) {
    (void)argc; (void)argv;
    uint32_t ticks = timer_get_ticks();
    uint32_t seconds = ticks / 100;
    vga_printf("System time: T+%u seconds since boot\n", seconds);
}

static void cmd_cat(int argc, char **argv) {
    if (argc < 2) {
        vga_puts("Usage: cat <text>\n");
        return;
    }
    for (int i = 1; i < argc; i++) {
        vga_puts(argv[i]);
        if (i + 1 < argc) vga_putchar(' ');
    }
    vga_putchar('\n');
}

/* ---- Command table ---- */

typedef struct {
    const char *name;
    void (*fn)(int argc, char **argv);
} command_t;

static const command_t commands[] = {
    { "help",     cmd_help     },
    { "echo",     cmd_echo     },
    { "clear",    cmd_clear    },
    { "version",  cmd_version  },
    { "uptime",   cmd_uptime   },
    { "meminfo",  cmd_meminfo  },
    { "color",    cmd_color    },
    { "uname",    cmd_uname    },
    { "whoami",   cmd_whoami   },
    { "hostname", cmd_hostname },
    { "reboot",   cmd_reboot   },
    { "halt",     cmd_halt     },
    { "ps",       cmd_ps       },
    { "date",     cmd_date     },
    { "cat",      cmd_cat      },
    { 0, 0 }
};

static void print_prompt(void) {
    vga_set_color(VGA_LIGHT_GREEN, VGA_BLACK);
    vga_puts("root@");
    vga_puts(HOSTNAME);
    vga_set_color(VGA_LIGHT_GREY, VGA_BLACK);
    vga_puts(":~# ");
}

static void execute(char *line) {
    /* Tokenize */
    char *argv[MAX_ARGS];
    int   argc = 0;
    char *p = line;

    while (*p) {
        while (*p == ' ') p++;
        if (!*p) break;
        argv[argc++] = p;
        while (*p && *p != ' ') p++;
        if (*p) *p++ = '\0';
        if (argc >= MAX_ARGS) break;
    }
    if (!argc) return;

    for (int i = 0; commands[i].name; i++) {
        if (strcmp(argv[0], commands[i].name) == 0) {
            commands[i].fn(argc, argv);
            return;
        }
    }

    vga_set_color(VGA_LIGHT_RED, VGA_BLACK);
    vga_printf("%s: command not found\n", argv[0]);
    vga_set_color(VGA_LIGHT_GREY, VGA_BLACK);
}

void shell_run(void) {
    char buf[CMD_BUF_SIZE];
    int  pos = 0;

    print_prompt();

    while (1) {
        char c = keyboard_getchar();

        if (c == '\n') {
            vga_putchar('\n');
            buf[pos] = '\0';
            if (pos > 0) {
                execute(buf);
            }
            pos = 0;
            print_prompt();
        } else if (c == '\b') {
            if (pos > 0) {
                pos--;
                vga_delete_last_char();
            }
        } else if (pos < CMD_BUF_SIZE - 1) {
            buf[pos++] = c;
            vga_putchar(c);
        }
    }
}
