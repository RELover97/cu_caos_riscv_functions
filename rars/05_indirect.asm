# RV64: two ways to call the same leaf. No stack needed in leaf.
.text
.globl main
main:
    li a0, 20
    jal ra, twice          # Direct target, immediate offset.
    li a0, 20
    la t0, twice           # Address of function, not contents.
    jalr ra, 0(t0)         # Indirect call via register; a0=40 again.
finished:
    # a0=40; ra points to finished.
    li a7, 10
    ecall
twice:
    add a0, a0, a0
    jalr zero, 0(ra)
