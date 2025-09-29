CC = gcc
CFLAGS = -Wall
LDFLAGS =
LDLIBS =

test: test.o
	$(CC) $(LDFLAGS) test.o $(LDLIBS) -o test

test.o:

.PHONY: clean
clean:
	rm -f *.o *.a a.out core test *.png

.PHONY: all
all: clean test
