section .note.GNU-stack noalloc noexec nowrite progbits

; Multiboot header - tells GRUB this is a kernel
MBOOT_MAGIC    equ 0x1BADB002
MBOOT_ALIGN    equ 1 << 0
MBOOT_MEMINFO  equ 1 << 1
MBOOT_FLAGS    equ MBOOT_ALIGN | MBOOT_MEMINFO
MBOOT_CHECKSUM equ -(MBOOT_MAGIC + MBOOT_FLAGS)

section .multiboot
align 4
    dd MBOOT_MAGIC
    dd MBOOT_FLAGS
    dd MBOOT_CHECKSUM

section .bss
align 16
stack_bottom:
    resb 16384          ; 16 KiB kernel stack
stack_top:

section .text
global _start
extern kernel_main

_start:
    mov esp, stack_top  ; Set up stack
    push 0
    popf                ; Clear flags
    push ebx            ; Multiboot info pointer
    push eax            ; Multiboot magic number
    call kernel_main
    cli
.hang:
    hlt
    jmp .hang
