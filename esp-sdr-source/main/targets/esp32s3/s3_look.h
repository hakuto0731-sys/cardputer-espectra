// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <stdbool.h>
#include <stdint.h>

typedef const char *(*look_acquire_fn)(unsigned n, unsigned rate, unsigned *elapsed_us);

bool s3_look_command(const char *line, unsigned frequency_mhz,
                            look_acquire_fn acquire, const uint32_t *words);
