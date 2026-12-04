CC := /usr/bin/gcc
CFLAGS := -std=c99 -Wall -Wextra -Werror -O2 -I./c99
LDFLAGS := -lm

TARGET := c99/p8_tool
SRCS := c99/non_exo_p8.c c99/p8_tool.c
HDRS := c99/non_exo_p8.h

.PHONY: all clean

all: $(TARGET)

$(TARGET): $(SRCS) $(HDRS)
	$(CC) $(CFLAGS) $(SRCS) -o $(TARGET) $(LDFLAGS)

clean:
	rm -f $(TARGET)
