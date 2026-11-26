    .text
    .globl count_digits

# void count_digits(FILE *fin, FILE *fout)
# a0=fin, a1=fout; fgetc/fprintf may overwrite a*, t*, ra.
# 32-byte frame: [sp+0] old s3, +8 old s2, +16 old s1, +24 return address.

count_digits:
    addi sp, sp, -32
    sd ra, 24(sp)
    sd s1, 16(sp)
    sd s2, 8(sp)
    sd s3, 0(sp)

    mv s1, a0               # Keep input stream alive across calls.
    mv s2, a1               # Keep output stream alive across calls.
    li s3, 0                # uint64_t digit counter.

.Lread:
    mv a0, s1               # fgetc(fin): a0 is both argument and result.
    call fgetc
    li t0, -1               # EOF in the target glibc; check the full int.
    beq a0, t0, .Lprint
    li t0, 48               # ASCII '0'
    blt a0, t0, .Lread      # Outside range: do not count.
    li t0, 57               # ASCII '9'
    blt t0, a0, .Lread
    addi s3, s3, 1
    j .Lread

.Lprint:
    mv a0, s2               # fprintf(fout, "%llu\n", count)
    la a1, .Lformat
    mv a2, s3
    call fprintf

    ld s3, 0(sp)            # Restore caller's registers, not our local values.
    ld s2, 8(sp)
    ld s1, 16(sp)
    ld ra, 24(sp)
    addi sp, sp, 32
    ret

.section .rodata

.Lformat:
    .asciz "%llu\n"
