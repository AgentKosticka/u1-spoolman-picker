set -eu
mkdir -p local
linker=aarch64-linux-gnu-ld
if [ -x local/cross/usr/bin/aarch64-linux-gnu-ld ]; then
 export LD_LIBRARY_PATH=$PWD/local/cross/usr/lib/x86_64-linux-gnu
 linker=local/cross/usr/bin/aarch64-linux-gnu-ld
fi
clang --target=aarch64-linux-gnu -ffreestanding -fno-stack-protector -fno-pic -Os -c native.c -o local/native.o
$linker -T native.ld local/native.o -o local/native.elf
