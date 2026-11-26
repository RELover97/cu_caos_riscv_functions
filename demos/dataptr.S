    .section .data.rel.ro,"aw",@progbits
    .balign 8
    .globl dataptr
dataptr: .dword data1        # External C symbol; linker fixes pointer.
