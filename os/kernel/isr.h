#ifndef ISR_H
#define ISR_H

#include "idt.h"
#include <stdint.h>

typedef void (*irq_handler_t)(registers_t *);

void isr_handler(registers_t *regs);
void irq_handler(registers_t *regs);
void irq_install_handler(int irq, irq_handler_t handler);
void irq_uninstall_handler(int irq);

#endif
