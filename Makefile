CROSS ?= riscv64-linux-gnu-
CC_RV = $(CROSS)gcc
QEMU ?= qemu-riscv64
SYSROOT ?= /usr/riscv64-linux-gnu
# glibc cross packages in Debian normally use the hard-float LP64D ABI.
ARCH ?= -march=rv64gc -mabi=lp64d
CFLAGS_RV = $(ARCH) -O0 -g -Wall -Wextra -fno-pie

# Учебные .S не содержат .note.GNU-stack: задаём неисполняемый стек линкеру.
STACK_LDFLAGS = -Wl,-z,noexecstack
LDFLAGS_RV = $(ARCH) -g -static -no-pie -Wl,--no-relax $(STACK_LDFLAGS)
TASKS = count_digits work fib
BINS = $(addprefix build/,$(TASKS))
.PHONY: all demos check check-c inspect dynamic frames clean
all: $(BINS) demos
build:
	mkdir -p $@
build/%.o: asm/%.S | build
	$(CC_RV) $(ARCH) -g -fno-pic -fno-pie -c $< -o $@
$(BINS): build/%: drivers/%.c build/%.o | build
	$(CC_RV) $(CFLAGS_RV) $^ $(LDFLAGS_RV) -o $@
build/leaf: demos/leaf_main.c demos/leaf.S | build
	$(CC_RV) $(CFLAGS_RV) $^ $(LDFLAGS_RV) -o $@
build/nested: demos/nested_main.c demos/nested.S | build
	$(CC_RV) $(CFLAGS_RV) $^ $(LDFLAGS_RV) -o $@
build/dataptr: demos/dataptr_main.c demos/dataptr.S | build
	$(CC_RV) $(CFLAGS_RV) $^ $(LDFLAGS_RV) -o $@
# ELF lab: explicit sections for global objects, then ordinary CRT + libc.
build/elf_layout.o: demos/elf_layout.c | build
	$(CC_RV) $(CFLAGS_RV) -fno-common -msmall-data-limit=0 -c $< -o $@
build/elf_layout: build/elf_layout.o
	$(CC_RV) $(LDFLAGS_RV) $< -o $@
.PHONY: elf-layout
elf-layout: build/elf_layout
	$(CROSS)readelf -SW build/elf_layout.o
	$(CROSS)readelf -sW build/elf_layout.o
	$(CROSS)readelf -x .data -x .rodata build/elf_layout.o
	$(CROSS)readelf -lW build/elf_layout
	$(CROSS)readelf -sW build/elf_layout | grep -E ' (main|seed|bonus|result)$$'
build/hello: demos/hello.c | build
	$(CC_RV) $(CFLAGS_RV) $< $(LDFLAGS_RV) -o $@
build/%.demo.o: demos/%.S | build
	$(CC_RV) $(ARCH) -g -c $< -o $@
demos: build/elf_layout build/leaf build/nested build/dataptr build/hello build/sections.demo.o build/data_big.demo.o build/bss_big.demo.o build/dataptr.demo.o
check: all
	python3 tests/check.py --runner '$(QEMU)' --dir build
check-c:
	mkdir -p build/native
	$(foreach t,$(TASKS),$(CC) -std=c11 -O0 -g -Wall -Wextra drivers/$(t).c c/$(t).c -o build/native/$(t) &&) true
	python3 tests/check.py --dir build/native
inspect: all
	$(CROSS)readelf -hSWr build/count_digits.o
	$(CROSS)objdump -dr -M no-aliases build/count_digits.o
	$(CROSS)readelf -lW build/count_digits
	$(CROSS)readelf -sW build/count_digits | grep -E 'count_digits|fgetc|fprintf'
	$(CROSS)readelf -SW build/sections.demo.o
	ls -l build/data_big.demo.o build/bss_big.demo.o
	$(CROSS)readelf -rW build/dataptr.demo.o
build/hello_dynamic: demos/hello.c | build
	$(CC_RV) $(ARCH) -g $< $(STACK_LDFLAGS) -o $@
dynamic: build/hello_dynamic
	$(QEMU) -L $(SYSROOT) $<
frames: | build
	$(CC_RV) $(ARCH) -O1 -g -fno-omit-frame-pointer -S demos/frame.c -o build/frame_with.s
	$(CC_RV) $(ARCH) -O1 -g -fomit-frame-pointer -S demos/frame.c -o build/frame_without.s
clean:
	rm -rf build
