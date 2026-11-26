    .text
    .globl get_data
get_data:
    la t0, initialized
    ld a0, 0(t0)
    ret
    .section .rodata
    .globl message
message: .asciz "ELF sections"
    .data
    .balign 8
    .globl initialized
initialized: .dword 42
    .bss
    .balign 8
    .globl buffer
buffer: .zero 1048576
