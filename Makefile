CC      ?= gcc
CFLAGS  ?= -std=c11 -O2 -Wall -Wextra -Werror -pedantic -Iinclude
LDFLAGS ?= -lm

BUILD_DIR := build
CORE_SRCS := \
	src/core/math_6dof.c \
	src/core/rov_model.c \
	src/core/allocator_qp.c \
	src/core/dob.c \
	src/core/controller_6dof.c \
	src/core/plant_rov.c

CORE_OBJS := $(patsubst src/core/%.c,$(BUILD_DIR)/core_%.o,$(CORE_SRCS))

TEST_BIN  := $(BUILD_DIR)/test_math_plant
SIM_BIN   := $(BUILD_DIR)/host_sim
MC_BIN    := $(BUILD_DIR)/mc_s1_s5
CORE_SO   := $(BUILD_DIR)/librov_core.so

.PHONY: all test mc asan clean

all: $(TEST_BIN) $(SIM_BIN) $(MC_BIN) $(CORE_SO)

$(BUILD_DIR):
	@mkdir -p $(BUILD_DIR)

$(BUILD_DIR)/core_%.o: src/core/%.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) -fPIC -c $< -o $@

$(CORE_SO): $(CORE_OBJS)
	$(CC) -shared $(CORE_OBJS) $(LDFLAGS) -o $@

$(TEST_BIN): tests/test_math_plant.c $(CORE_OBJS)
	$(CC) $(CFLAGS) $< $(CORE_OBJS) $(LDFLAGS) -o $@

$(SIM_BIN): src/host_sim/main_host_sim.c $(CORE_OBJS)
	$(CC) $(CFLAGS) $< $(CORE_OBJS) $(LDFLAGS) -o $@

$(MC_BIN): src/host_sim/mc_s1_s5.c $(CORE_OBJS)
	$(CC) $(CFLAGS) $< $(CORE_OBJS) $(LDFLAGS) -o $@

test: $(TEST_BIN)
	./$(TEST_BIN)

mc: $(MC_BIN)
	./$(MC_BIN) $(BUILD_DIR)/mc_results.csv

asan: CFLAGS = -std=c11 -g -O1 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer -Iinclude
asan: LDFLAGS = -fsanitize=address,undefined -lm
asan: clean $(TEST_BIN)
	./$(TEST_BIN)

clean:
	rm -rf $(BUILD_DIR)
