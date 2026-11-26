    .text
    .globl work

# void work(void): scanf two signed 64-bit numbers, print a-b.
# a and b are local objects; no global mutable variables.
# Arithmetic wraps modulo 2^64 on overflow (documented extension).
# Frame: +0 a, +8 b, +16 saved fp, +24 saved ra; fp = entry sp.
work:
    # prologue
    addi sp, sp, -32
    sd ra, 24(sp) # store ra
    sd s0, 16(sp) # store s0 = fp
    addi s0, sp, 32 # fp - frame pointer - pointer to 

    # prepare input args for scanf
    la a0, .Linput          # scanf("%lld %lld", &a, &b)
    addi a1, sp, 0          # Address of a, NOT contents of a.
    addi a2, sp, 8          # Address of b.

    call scanf

    li t0, 2 # number of args expected to be initialized
    bne a0, t0, .Ldone      # Do not read uninitialized locals on invalid input.

    ld t0, 0(sp)            # a
    ld t1, 8(sp)            # b

    # prepare input args for printf
    sub a1, t0, t1          # printf's second argument = a-b
    la a0, .Loutput

    call printf

.Ldone:
    # epilogue
    ld s0, 16(sp)
    ld ra, 24(sp)
    addi sp, sp, 32
    ret

.section .rodata

.Linput: .asciz "%lld %lld"

.Loutput: .asciz "%lld\n"
