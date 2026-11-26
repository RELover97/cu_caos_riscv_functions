# RV64: mixed frame matching image 21 (48 bytes).
.text
.globl main
main:
    andi sp, sp, -16
    li s1, 77
    jal ra, mixed
finished:
    # a0=106 (100+1+2+3); s1=77; sp restored.
    li a7, 10
    ecall
mixed:
    addi sp, sp, -48
    sd ra, 40(sp)
    sd s0, 32(sp)
    sd s1, 24(sp)
    addi s0, sp, 48
    li s1, 100
    sd s1, 16(sp)         # long long v1
    li t0, 1
    sw t0, 12(sp)         # int i1
    li t0, 2
    sw t0, 8(sp)          # int i2
    li t0, 3
    sw t0, 4(sp)          # int i3; +0 is padding, not initialized.
    ld a0, 16(sp)
    lw t0, 12(sp)
    add a0, a0, t0
    lw t0, 8(sp)
    add a0, a0, t0
    lw t0, 4(sp)
    add a0, a0, t0
    ld s1, 24(sp)
    ld s0, 32(sp)
    ld ra, 40(sp)
    addi sp, sp, 48
    ret
