# Detect cross-compiler, fall back to host gcc with -m32
CC_CROSS := i686-elf-gcc
LD_CROSS := i686-elf-ld
AS_CROSS := i686-elf-as

ifneq ($(shell which $(CC_CROSS) 2>/dev/null),)
    CC := $(CC_CROSS)
    LD := $(LD_CROSS)
    CFLAGS := -std=gnu99 -ffreestanding -O2 -Wall -Wextra -Ikernel
else
    CC := gcc
    LD := ld
    CFLAGS := -std=gnu99 -ffreestanding -O2 -Wall -Wextra -m32 \
              -fno-pie -fno-stack-protector -Ikernel
    LDFLAGS_EXTRA := -m elf_i386
    $(info Using host gcc with -m32 (install i686-elf-gcc for best results))
endif

NASM  := nasm
NASMFLAGS := -f elf32

LDFLAGS := $(LDFLAGS_EXTRA) -T linker.ld -nostdlib

ISO_DIR := iso
KERNEL  := $(ISO_DIR)/boot/kernel.elf
ISO     := unixos.iso

# Source files
ASM_SRCS := boot/boot.asm \
            kernel/gdt_asm.asm \
            kernel/idt_asm.asm

C_SRCS := kernel/kernel.c \
          kernel/string.c \
          kernel/vga.c \
          kernel/gdt.c \
          kernel/idt.c \
          kernel/isr.c \
          kernel/timer.c \
          kernel/keyboard.c \
          shell/shell.c

# Object files
ASM_OBJS := $(ASM_SRCS:.asm=.o)
C_OBJS   := $(C_SRCS:.c=.o)
ALL_OBJS := $(ASM_OBJS) $(C_OBJS)

.PHONY: all clean iso run

all: $(KERNEL)

$(KERNEL): $(ALL_OBJS) linker.ld
	@mkdir -p $(ISO_DIR)/boot
	$(LD) $(LDFLAGS) -o $@ $(ALL_OBJS)
	@echo "Kernel built: $@"

%.o: %.asm
	$(NASM) $(NASMFLAGS) -o $@ $<

%.o: %.c
	$(CC) $(CFLAGS) -c -o $@ $<

iso: $(KERNEL)
	grub-mkrescue -o $(ISO) $(ISO_DIR)
	@echo "ISO created: $(ISO)"

run: iso
	qemu-system-i386 -cdrom $(ISO) -m 256M

clean:
	rm -f $(ALL_OBJS) $(KERNEL) $(ISO)
