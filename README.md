# RISC-V III — функции, ABI и стек вызовов


**Среда:** Debian AArch64, GNU cross-toolchain для RV64GC/LP64D, QEMU user mode. RARS RV64 — для коротких опытов без libc. Установку инструментов и сборку проверьте заранее по расширенному README. Все учебные адреса на схемах условные; это не дамп вашего ELF.

**Как читать схемы:** адреса стека уменьшаются сверху вниз, строка обычно означает 8 байт. Фиолетовый — машинные инструкции, жёлтый — сохранённые значения или константы, голубой — аргументы, адреса и записанные данные, зелёный — новый результат, серый и `?` — значение ещё не записано. Серый пунктир — освобождённый кадр (байты не стираются). `R_main` — адрес продолжения вызывающей функции `main`; `R_left` и `R_right` — адреса инструкций после первого и второго рекурсивных вызовов соответственно. Эти адреса кода одинаковы для всех вызовов одной инструкции. `FP_main` — старое значение `s0` у вызывающего.

---

# Вызов функций и сохранение регистров

## 1. Как собрать первую программу


![Кросс-компиляция: две архитектуры](images/01-host-target.svg)

![От исходников к программе](images/02-build.svg)

![ELF — контейнер кода и данных](images/03-elf.svg)

![Зачем нужен QEMU?](images/04-qemu.svg)

![Какие инструменты и когда?](images/05-tools.svg)

**Терминал.** Проверяем хост и target; устанавливать пакеты лучше до начала семинара.

```bash
uname -m                         # aarch64
riscv64-linux-gnu-gcc -dumpmachine # riscv64-linux-gnu
```

**Поэтапная кросс-компиляция:**

Компиляция + ассемблирование:
```bash
riscv64-linux-gnu-gcc -march=rv64imd -mabi=lp64d -g -S demos/leaf_main.c -o build/leaf_main.s

riscv64-linux-gnu-as -march=rv64imd -mabi=lp64d -g build/leaf_main.s -o build/leaf_main.o
```

`-march` - набор доступных машинных инструкций (какие инструкции компилятор может использовать для генерации машинного кода)

`rv64imd` = 64-битная архитектура RISC-V, i = базовые целочисленные инструкции, m = целочисленное умножение и деление, d = операции с double

`-mabi` - соглашение о взаимодействии скомпилированного кода (размеры типов данных, правила передачи аргументов функций и возвращаемых значений, использовани регистров и стека)

`lp64d`: l = long ( 64 бита), p = pointer (64 бита), 64 = разрядность, d = double (передача вещественных аргументов двойной точности)

Ассемблирование:
```bash
riscv64-linux-gnu-as -march=rv64imd -mabi=lp64d -g demos/leaf.s -o build/leaf.o
```
Компоновка:
```bash
riscv64-linux-gnu-gcc -march=rv64imd -mabi=lp64d -static -g build/leaf_main.o build/leaf.o -o build/leaf
```
Выполнение:
```
qemu-riscv64 ./build/leaf
```

Включить код библиотеки языка С непосредственно в исполняемый файл на этапе компоновки (статическая компоновка): `-static`; в результате QEMU не потребуется искать динамический загрузчик и компоновщик для RISC-V. 

Можно явно указать путь до динамического загрузчика:
```
riscv64-linux-gnu-gcc demos/leaf.s demos/leaf_main.c

qemu-riscv64 -L /usr/riscv64-linux-gnu a.out
```

Явно указать точку старта:
```bash
riscv64-linux-gnu-ld -e main
```
но такая программа не считается корректной скомпилированной программой с точки зрения С, так как `main` - обычная функция с `ret` на неизвестный адрес. При компиляции с `gcc` вставляется точка `_start` и `CRT`

**Посмотреть точку старта:**
```bash
riscv64-linux-gnu-readelf -sW a.out | grep -E ' (_start|main)$'
```

**Команда кросс-компиляции до объектного файла**:
```bash
riscv64-linux-gnu-gcc -march=rv64gc -mabi=lp64d -g -c demos/leaf_main.c
```

**Команда кросс-компиляции до исполняемого файла**:
```bash
riscv64-linux-gnu-gcc -march=rv64gc -mabi=lp64d -g -static demos/leaf_main.c demos/leaf.s
```

**Исполнение файла для RISC-V архитектуры:**
```bash
qemu-riscv64 a.out
```

### 1.1. От исходного кода к памяти процесса


Откройте [elf_layout.c](demos/elf_layout.c). Это небольшой отдельный опыт: `main` возвращает 42 как статус завершения, ничего не печатает.

```bash
riscv64-linux-gnu-gcc -march=rv64imd -mabi=lp64d -static -g -c demos/elf_layout.c -o build/elf_layout.o

riscv64-linux-gnu-gcc -march=rv64imd -mabi=lp64d -static -g build/elf_layout.o -o build/elf_layout

./build/elf_layout
```

![Четыре сущности C](images/03a-elf-c.svg)

![Байты в секциях объектного файла](images/03b-elf-object.svg)

![Машинные инструкции: реальные байты .text](images/03b1-elf-text.svg)

![Таблица символов](images/03c-elf-symbols.svg)

![Как найти байты объекта в файле](images/03c1-elf-offsets.svg)

![От сегментов к памяти процесса](images/03d-elf-load.svg)

![Как загружается .bss](images/03e-elf-zero.svg)

**Команды для просмотра содержимого ELF файла**:

```bash
make build/elf_layout
riscv64-linux-gnu-readelf -hW build/elf_layout.o
riscv64-linux-gnu-readelf -SW build/elf_layout.o
riscv64-linux-gnu-objdump -dr build/elf_layout.o
riscv64-linux-gnu-readelf -sW build/elf_layout.o | grep -E ' (main|seed|bonus|result)$'
riscv64-linux-gnu-readelf -x .data -x .rodata build/elf_layout.o
riscv64-linux-gnu-readelf -lW build/elf_layout
riscv64-linux-gnu-readelf -sW build/elf_layout | grep -E ' (main|seed|bonus|result)$'
qemu-riscv64 build/elf_layout; echo $?   # 42
```

![](images/01-header.png)

![](images/02-sections.png)

![](images/03-segments.png)

![](images/04-symbols.png)

![](images/05-relocations.png)

![](images/06-dynamic.png)

На графических схемах один квадрат с двумя hex-цифрами обозначает один байт. Цвет объекта сохраняется от исходника до памяти. Схема `.text` показывает первые восемь байтов реального объекта Clang; пролог `main` подробно разберём позднее при изучении стека.

Сопоставьте `Ndx` символа с номером секции в `readelf -SW`. В `.o` это смещение, после компоновки — виртуальный адрес. В `readelf -lW` найдите `LOAD` и `Section to Segment mapping`. Адреса на слайдах условные; реальные выдаст ваш ELF. Секции могут объединяться в один сегмент, например `.rodata` и `.text`.

![Проверка в живой памяти через GDB](images/03f-elf-gdb.svg)

Команды подключения GDB для этого опыта — в [расширенном README, раздел 1.0](self-study/README.md). На занятии достаточно показать слайд; саму отладку можно перенести на второй семинар.


### 1.2. Первый вызов C → ассемблер

Сначала откройте [C-драйвер leaf_main.c](demos/leaf_main.c), затем [leaf.S](demos/leaf.S). Цель — получить результат 42 от ассемблерной функции, вызванной из C.


![Первая функция: сложить два числа](images/06-leaf-contract.svg)

![Как leaf_main.c и leaf.S попадают в память процесса](images/06a-leaf-memory-map.svg)

На схеме показан **статический** вариант, используемый в проекте: код `printf` включён в ELF. Значение `42` находится в `a0`, а не в ELF или обязательно на стеке. `add_two` не создаёт кадра. Глобальные данные и куча явно не используются нашим кодом, но могут использоваться libc/CRT. Права секций на схеме типичные; фактические права определяет сегмент загрузки.

![Как устроен leaf.S](images/07-leaf-file.svg)

![Тело и конец leaf.S](images/08-leaf-body.svg)

![Как C находит add_two?](images/09-link-symbol.svg)

![Что такое CRT](images/09a-crt.svg)

**Короткий опыт:** в `leaf.S` оставлены только `.text`, `.globl`, метка и две инструкции. `.type`, `.size` и `.note.GNU-stack` здесь не нужны; подробности и эксперимент — в расширенном README. Неисполняемый стек задаём ключом линкера `-Wl,-z,noexecstack`. Чтобы увидеть стартовые файлы, GCC можно вызвать с `-###`.


**Живая сборка: объектники отдельно, затем исполняемый файл.**

```bash
mkdir -p build

riscv64-linux-gnu-gcc -march=rv64gc -mabi=lp64d -g -c demos/leaf.S -o build/leaf.o

riscv64-linux-gnu-gcc -march=rv64gc -mabi=lp64d -g -c demos/leaf_main.c -o build/leaf_main.o

file build/leaf.o

riscv64-linux-gnu-readelf -sW build/leaf_main.o | grep add_two

riscv64-linux-gnu-readelf -sW build/leaf.o | grep add_two

riscv64-linux-gnu-gcc -march=rv64gc -mabi=lp64d -g -static -no-pie \
    -Wl,--no-relax -Wl,-z,noexecstack build/leaf_main.o build/leaf.o -o build/leaf

file build/leaf

qemu-riscv64 build/leaf          # 42
```

В таблице символов C-объекта найдите `UND`, в asm-объекте — определение `add_two`. Для настоящих задач с libc нужна стандартная точка входа CRT, а не собственная `_start`.



## 2. Что делает процессор при вызове и возврате


На схемах ниже адреса условные, каждая показанная машинная инструкция занимает 4 байта (без сжатия). Цветные ячейки `.text` — места инструкций в виртуальной памяти: голубой — текущий PC, зелёный — новая цель, жёлтый — адрес продолжения после вызова. Серые ячейки стека остаются неизменными. Стрелки показывают перенос управления или обновление регистров, а не перемещение инструкций в памяти.

![jal rd, label — прямой вызов](images/10-jal.svg)

![jalr rd, imm(rs) — адрес из регистра](images/11-jalr.svg)

![ret — вернуться по адресу из ra](images/12-ret.svg)

![call label — удобная запись вызова](images/13-call.svg)

![call: как работают две инструкции](images/13a-call-execution.svg)

```
auipc ra, 0x2
```
есть
```
ra = pc + (0x2 << 12)
ra = 0x3000
```
```
jalr ra, 0(ra)
```
есть
```
target = (ra + 0) & ~1
ra     = pc + 4
pc     = target
```
Итого
```
ra = 0x1008
pc = 0x3000
```
то есть `ra`содержит корректный адрес возврата


**Опыт RARS:** [01_call.asm](rars/01_call.asm). RV64 → Assemble → Step. Следите за `pc`, `ra`, `sp`, `a0`. После `jal` в `ra` адрес `after_call`; после возврата `a0=42`. [05_indirect.asm](rars/05_indirect.asm) — тот же вызов сначала через `jal`, затем по адресу через `jalr`. Адреса RARS смотрите в Text Segment.

## 3. Зачем нужен стек


![Где находится стек?](images/14-memory.svg)

![Почему одного ra недостаточно?](images/15-ra-lost.svg)

![Какие регистры переживают вызов?](images/16-abi.svg)

![Шаг 1. Выделить место на стеке](images/17-stack-reserve.svg)

![Шаг 2. Сохранить регистры](images/18-stack-save.svg)

![Шаг 3. Вызвать twice](images/19-stack-nested.svg)

![Шаг 4. Восстановить и освободить](images/20-stack-restore.svg)

**Опыт RARS:** [02_stack.asm](rars/02_stack.asm). В C это `twice_plus_one(x) = twice(x) + 1`. До вызова `s1=77`, внутри `outer` — `s1=1`. Выполните по шагам и найдите в памяти два сохранённых значения. Перед выходом: `a0=41`, `s1=77`, исходный выровненный `sp`.

Код для кросс-компиляции: [demos/nested_main.c](demos/nested_main.c), [demos/nested.S](demos/nested.S)

```bash
riscv64-linux-gnu-gcc -march=rv64gc -mabi=lp64d -g -static demos/nested.s demos/nested_main.c -o build/nested

qemu-riscv64 build/nested  
```

## 4. Задача 1 — count_digits

Сначала открываем [C-эталон](c/count_digits.c) и [драйвер](drivers/count_digits.c). Затем переходим к [решению на ассемблере](asm/count_digits.S).


![Задача 1. Сначала алгоритм на C](images/21-count-c.svg)

![Как управление доходит до count_digits?](images/22-count-start.svg)

![Задача 1: код, данные и стек](images/22a-count-memory.svg)

![Что надо сохранить между вызовами?](images/23-count-liveness.svg)

![count_digits: выделить 32 байта](images/24-count-reserve.svg)

![count_digits: заполнить кадр](images/25-count-save.svg)

![count_digits: один проход цикла](images/26-count-loop.svg)

![count_digits: подготовить fprintf](images/27-count-print.svg)

![count_digits: эпилог](images/28-count-return.svg)

![count_digits: освободить кадр](images/28a-count-free.svg)

![Секции задачи 1: что где лежит?](images/29-elf-sections.svg)

**Живой запуск и исследование ELF.**

```bash
make build/count_digits
printf '235 and $10\n' | qemu-riscv64 build/count_digits  # 5
printf '\377\0009' | qemu-riscv64 build/count_digits      # 1
riscv64-linux-gnu-readelf -SW build/count_digits.o
riscv64-linux-gnu-objdump -dr -M no-aliases build/count_digits.o
riscv64-linux-gnu-objdump -s -j .rodata build/count_digits.o
riscv64-linux-gnu-readelf -lW build/count_digits
```

Найдите `.text`, `.rodata`, релокации вызовов `fgetc` и `fprintf`. Посмотрите `readelf -hW build/count_digits`: точка входа — адрес стартового кода, не `main`. Чтобы увидеть реальные инструкции запуска:

```bash
riscv64-linux-gnu-objdump -d --disassemble=_start build/count_digits
riscv64-linux-gnu-objdump -d --disassemble=main build/count_digits
```

---

# Локальные переменные, fp и рекурсия

## 5. Задача 2 — work

Откройте [решение на C](c/work.c). Теперь откройте [work.S](asm/work.S).


![Задача 2. Сначала C](images/30-work-c.svg)

![work: выделение кадра](images/31-work-reserve.svg)

![work: пролог и новый fp](images/32-work-save.svg)

![work: передаём адреса в scanf](images/33-work-addresses.svg)

![work: что изменила scanf?](images/34-work-scanf.svg)

![work: загрузить значения, вычислить](images/35-work-sub.svg)

![work: вернуть стек вызывающему](images/36-work-free.svg)

**Опыт:** [03_locals.asm](rars/03_locals.asm) — модель записи локальных объектов без libc. В RARS смотрим адреса `a1/a2` и две ячейки памяти; результат `a0=25`.

```bash
make build/work
printf '19 -6\n' | qemu-riscv64 build/work  # 25
printf '19 x\n' | qemu-riscv64 build/work   # ничего не выводит
```

## 6. Зачем нужен frame pointer


![Зачем нужен frame pointer?](images/37-fp.svg)

Сравните `count_digits` (кадр без `fp`) и `work` (с `fp`): обе функции корректны.

## 7. Задача 3 — рекурсивная fib

Сначала [C-алгоритм](c/fib.c): порядок вызовов задан отдельными операторами. Затем [fib.S](asm/fib.S). В следующих девяти состояниях не меняем условные адреса, чтобы видеть, какие кадры принадлежат какому вызову.


![Задача 3. Рекурсия на примере fib(3)](images/38-fib-tree.svg)

![Зачем сохранять n и left?](images/39-fib-plan.svg)

![fib(3) · 1/9. Создать первый кадр](images/40-fib-1.svg)

![fib(3) · 2/9. Войти в fib(2)](images/41-fib-2.svg)

![fib(3) · 3/9. База fib(1)](images/42-fib-3.svg)

![fib(3) · 4/9. Запомнить F(1)](images/43-fib-4.svg)

![fib(3) · 5/9. База fib(0)](images/44-fib-5.svg)

![fib(3) · 6/9. Вернуться из fib(2)](images/45-fib-6.svg)

![fib(3) · 7/9. Запомнить F(2)](images/46-fib-7.svg)

![fib(3) · 8/9. Второй результат](images/47-fib-8.svg)

![fib(3) · 9/9. Вернуться в main](images/48-fib-9.svg)

**Опыт:** [04_fib.asm](rars/04_fib.asm). Запускаем `fib(3)`, наблюдаем `sp`, `s0`, `ra`, `a0`; базовые вызовы не создают кадр. Стоп на `finished`, результат 2.

```bash
make build/fib
qemu-riscv64 build/fib 0  # 0
qemu-riscv64 build/fib 3  # 2
qemu-riscv64 build/fib 5  # 5
```

## 8. Сравнить рисунок с реальным стеком


![GDB + QEMU: два терминала](images/49-gdb-connect.svg)

![GDB: от схемы к реальной памяти](images/50-gdb-inspect.svg)

В первом терминале:

```bash
qemu-riscv64 -g 1234 build/fib 3
```

Во втором:

```bash
gdb-multiarch build/fib
```

```gdb
target remote localhost:1234
break *fib
continue
info registers a0 sp ra s0 pc
set $entrysp = $sp
display/i $pc
si
```

Выполните `si` до сохранения `n` в `8(sp)` включительно. Затем:

```gdb
p/x $entrysp-$sp
x/4gx $sp
p/d *(long long*)($sp+8)
continue
continue
bt
delete breakpoints
continue
```

Ожидаем размер кадра 32, на первом входе `n=3`, на следующих входах `a0=2` и `a0=1`. Число шагов пролога зависит от машинного кода. При удалении breakpoint программа завершится с выводом `2`.

---

# Дополнительо


![Статическая и динамическая сборка](images/51-static-dynamic.svg)

`make dynamic` — динамическая сборка и запуск через QEMU с указанием target sysroot.


![C и asm: общий объект данных](images/52-dataptr.svg)

![Чем .bss отличается от .data?](images/53-bss.svg)

```bash
make demos
qemu-riscv64 build/dataptr
riscv64-linux-gnu-readelf -rW build/dataptr.demo.o
ls -l build/*big.demo.o
riscv64-linux-gnu-readelf -SW build/bss_big.demo.o
```


![48 байт: объекты разного размера](images/54-mixed.svg)

![Цепочка frame pointer](images/55-fp-chain.svg)

[06_mixed_frame.asm](rars/06_mixed_frame.asm) — демонстрация кадра из 48 байт, ожидаем `a0=106`, `s1=77`. `make frames` — сравнить генерацию кода с `fp` и без него.

**Вся теория, детали инструкций, команды GDB и тесты:** [расширенный README](self-study/README.md).
