.text
.globl fib

fib:
    li  t0, 1
    ble a0, t0, base        # F(0)=0, F(1)=1; база рекурсии без кадра

    addi sp, sp, -32        # создаём кадр текущего вызова fib(n)
    sd   ra, 24(sp)         # сохраняем адрес возврата
    sd   s0, 16(sp)         # сохраняем старый fp
    addi s0, sp, 32         # новый fp = старый sp

    sd   a0, 8(sp)          # [sp+8]  = исходный n
    addi a0, a0, -1
    jal  ra, fib            # a0 = F(n-1)

    sd   a0, 0(sp)          # [sp+0]  = F(n-1)
    ld   a0, 8(sp)          # снова загружаем исходный n
    addi a0, a0, -2
    jal  ra, fib            # a0 = F(n-2)

    ld   t0, 0(sp)          # t0 = F(n-1)
    add  a0, a0, t0         # a0 = F(n-2) + F(n-1)

    ld   s0, 16(sp)
    ld   ra, 24(sp)
    addi sp, sp, 32         # уничтожаем кадр текущего вызова

base:
    ret