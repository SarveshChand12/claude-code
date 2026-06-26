#include "timer.h"
#include "isr.h"

#define PIT_FREQ 1193180

static volatile uint32_t ticks = 0;

static void timer_callback(registers_t *regs) {
    (void)regs;
    ticks++;
}

void timer_init(uint32_t frequency) {
    uint32_t divisor = PIT_FREQ / frequency;
    irq_install_handler(0, timer_callback);
    /* Command: channel 0, lobyte/hibyte, rate generator */
    __asm__ volatile("outb %0, %1" : : "a"((uint8_t)0x36), "Nd"((uint16_t)0x43));
    __asm__ volatile("outb %0, %1" : : "a"((uint8_t)(divisor & 0xFF)),  "Nd"((uint16_t)0x40));
    __asm__ volatile("outb %0, %1" : : "a"((uint8_t)(divisor >> 8)),    "Nd"((uint16_t)0x40));
}

uint32_t timer_get_ticks(void) {
    return ticks;
}

void timer_wait(uint32_t ticks_to_wait) {
    uint32_t end = ticks + ticks_to_wait;
    while (ticks < end) __asm__ volatile("hlt");
}
