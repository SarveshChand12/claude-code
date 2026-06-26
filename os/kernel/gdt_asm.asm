section .note.GNU-stack noalloc noexec nowrite progbits

global gdt_flush

gdt_flush:
    mov eax, [esp+4]    ; Get GDT pointer argument
    lgdt [eax]          ; Load GDT
    mov ax, 0x10        ; Data segment selector (index 2, GDT, ring 0)
    mov ds, ax
    mov es, ax
    mov fs, ax
    mov gs, ax
    mov ss, ax
    jmp 0x08:.flush     ; Far jump to code segment (index 1)
.flush:
    ret
