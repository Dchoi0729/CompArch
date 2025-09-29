#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <inttypes.h>

#define REPEAT 1000000
#define CACHELINE 64


void clflush(volatile void *p, size_t size) {
    uintptr_t addr = (uintptr_t)p & ~(CACHELINE - 1);
    uintptr_t end  = (uintptr_t)p + size;
    for (; addr < end; addr += CACHELINE) {
        asm volatile("clflush (%0)" :: "r"((const void*)addr));
    }
}

uint64_t rdtsc(void) {
    uint32_t a, d;
    asm volatile ("rdtsc" : "=a"(a), "=d"(d));
    return ((uint64_t)d << 32) | a;
}

void memtest(int power) {
    size_t size = 1;
    while (power > 0) {
        size *= 2;
        power--;
    }

    uint64_t start, end, clock = 0;
    char *lineBuffer     = (char *)malloc(size);
    char *lineBufferCopy = (char *)malloc(size);

    if (!lineBuffer || !lineBufferCopy) { perror("malloc"); exit(1); }

    for (int i = 0; i < size; i++) lineBuffer[i] = '1';
    for (int i = 0; i < size; i++) lineBufferCopy[i] = '0';

    memcpy(lineBufferCopy, lineBuffer, size);
    clflush(lineBuffer, size);
    clflush(lineBufferCopy, size);
    
    for (long rep = 0; rep < REPEAT; rep++) {
	// First operation
        clflush(lineBuffer, size);
        clflush(lineBufferCopy, size);
        asm volatile("mfence" ::: "memory");

        asm volatile("lfence" ::: "memory");
        start = rdtsc();

        memcpy(lineBufferCopy, lineBuffer, size);
        
        asm volatile("lfence" ::: "memory");
        end = rdtsc();
        clock += (end - start);
        printf("First: %" PRIu64 "\n", end - start);

	// Identical second operation
	clflush(lineBuffer, size);
	clflush(lineBufferCopy, size);
	asm volatile("mfence" ::: "memory");
	asm volatile("lfence" ::: "memory");
	start = rdtsc();

	memcpy(lineBufferCopy, lineBuffer, size);

	asm volatile("lfence" ::: "memory");
	end = rdtsc();

        clock += (end - start);
        printf("Second: %" PRIu64 "\n", end - start);
    }
    free(lineBufferCopy);
    free(lineBuffer);
}

int main(int argc, char **argv) {
    if (argc != 2) {
        printf("Usage: ./test {data size 2^x}\n");
        return 0;
    }
    memtest(atoi(argv[1]));
    return 0;
}
