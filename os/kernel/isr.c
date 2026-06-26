#include "isr.h"
#include "vga.h"
#include "string.h"

static irq_handler_t irq_handlers[16];

static const char *exception_messages[] = {
    "Division By Zero",
    "Debug",
    "Non Maskable Interrupt",
    "Breakpoint",
    "Into Detected Overflow",
    "Out of Bounds",
    "Invalid Opcode",
    "No Coprocessor",
    "Double Fault",
    "Coprocessor Segment Overrun",
    "Bad TSS",
    "Segment Not Present",
    "Stack Fault",
    "General Protection Fault",
    "Page Fault",
    "Unknown Interrupt",
    "Coprocessor Fault",
    "Alignment Check",
    "Machine Check",
    "Reserved",
    "Reserved", "Reserved", "Reserved", "Reserved",
    "Reserved", "Reserved", "Reserved", "Reserved",
    "Reserved", "Reserved", "Reserved", "Reserved",
};

void isr_handler(registers_t *regs) {
    vga_set_color(VGA_WHITE, VGA_RED);
    vga_puts("\n\n  *** KERNEL PANIC: ");
    if (regs->int_no < 32)
        vga_puts(exception_messages[regs->int_no]);
    else
        vga_puts("Unknown Exception");
    vga_printf(" (INT %d, ERR %x) ***\n", regs->int_no, regs->err_code);
    vga_printf("  EIP=%x  CS=%x  EFLAGS=%x\n", regs->eip, regs->cs, regs->eflags);
    vga_printf("  EAX=%x  EBX=%x  ECX=%x  EDX=%x\n",
               regs->eax, regs->ebx, regs->ecx, regs->edx);
    vga_puts("\n  System halted.\n");
    for (;;) __asm__ volatile("cli; hlt");
}

void irq_install_handler(int irq, irq_handler_t handler) {
    irq_handlers[irq] = handler;
}

void irq_uninstall_handler(int irq) {
    irq_handlers[irq] = 0;
}

#define PIC1 0x20
#define PIC2 0xA0

void irq_handler(registers_t *regs) {
    uint8_t irq = regs->int_no - 32;

    /* Send EOI to PICs */
    if (irq >= 8) {
        __asm__ volatile("outb %0, %1" : : "a"((uint8_t)0x20), "Nd"((uint16_t)PIC2));
    }
    __asm__ volatile("outb %0, %1" : : "a"((uint8_t)0x20), "Nd"((uint16_t)PIC1));

    if (irq_handlers[irq])
        irq_handlers[irq](regs);
}
