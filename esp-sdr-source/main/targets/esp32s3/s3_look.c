// SPDX-License-Identifier: GPL-3.0-or-later
/* ESPectra LOOK protocol, adapted for the ESP32-S3's burst receiver.
 * The wire format and window maximum are based on ESPectra (GPL-3.0-or-later):
 * https://github.com/kototoibashi/espectra/tree/8b64eec/firmware/look
 * Unlike SPEC, each record represents one separate RF acquisition.
 */
#include "s3_look.h"
#include "burst_parse.h"
#include "burst_serial.h"
#include "ring_capture.h"
#include "esp_rom_crc.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define LOOK_HEADER 16u
#define LOOK_BATCH 8u
#define LOOK_MAX_BINS 511u
#define LOOK_MAX_RECORD (1u + (LOOK_MAX_BINS * 6u + 7u) / 8u)
#define LOOK_MAX_FRAME (LOOK_HEADER + LOOK_BATCH * LOOK_MAX_RECORD + 4u)

typedef struct {
    uint8_t peak[LOOK_MAX_BINS];
    uint8_t block[LOOK_MAX_FRAME];
} look_workspace_t;

static bool send_text(const char *text) {
    return burst_serial_send(text, strlen(text));
}

static void put32(uint8_t *p, uint32_t x) {
    for (unsigned j = 0; j < 4; j++) p[j] = (uint8_t)(x >> (j * 8));
}

/* 1 dB offsets from the lowest non-DC code, packed LSB first. */
static void pack_record(uint8_t *out, unsigned half, const uint8_t *peak) {
    unsigned width = 2u * half + 1u, floor = 255u;
    for (unsigned j = 0; j < width; j++)
        if ((j + 1u < half || j > half + 1u) && peak[j] < floor) floor = peak[j];
    *out++ = (uint8_t)floor;
    uint32_t bits = 0;
    unsigned held = 0;
    for (unsigned j = 0; j < width; j++) {
        unsigned step = peak[j] > floor ? (peak[j] - floor + 1u) / 2u : 0u;
        bits |= (uint32_t)(step > 63u ? 63u : step) << held;
        for (held += 6u; held >= 8u; held -= 8u, bits >>= 8u) *out++ = (uint8_t)bits;
    }
    if (held) *out = (uint8_t)bits;
}

static bool send_block(uint8_t *p, uint32_t seq, uint32_t snapshots,
                       unsigned held, unsigned half, unsigned record) {
    memcpy(p, "LKB1", 4);
    put32(p + 4, seq);
    put32(p + 8, snapshots);
    p[12] = (uint8_t)held;
    p[13] = (uint8_t)half;
    p[14] = p[15] = 0;
    size_t size = LOOK_HEADER + held * record;
    put32(p + size, esp_rom_crc32_le(0, p, size));
    return burst_serial_send(p, size + 4u);
}

bool s3_look_command(const char *line, unsigned frequency_mhz,
                            look_acquire_fn acquire, const uint32_t *words) {
    if (strncmp(line, "LOOK ", 5)) return false;
    unsigned arg[5] = {0, 0, 0, 0, 1};
    int got = burst_parse_uints(line + 5, arg, 5);
    unsigned ms = arg[0], rate = arg[1], n = arg[2], half = arg[3], dwell = arg[4];
    /* S3 supports 80, 40 and 16 MS/s, and the same FFT sizes as ESPectra LOOK.
     * half >= 2 leaves at least two non-DC reference bins. */
    if ((got != 4 && got != 5) || ms > 86400000u ||
        (rate != 0 && rate != 1 && rate != 6) || (n != 256u && n != 512u) ||
        half < 2u || half >= n / 2u || !dwell || dwell > 16380u / n) {
        send_text("ERR look_args\n");
        return true;
    }
    unsigned record = 1u + ((2u * half + 1u) * 6u + 7u) / 8u;
    look_workspace_t *ws = malloc(sizeof(*ws));
    if (!ws) {
        send_text("ERR spectrum_memory\n");
        return true;
    }
    char text[128];
    snprintf(text, sizeof(text), "LOOK %u %u %u %u\n",
             n, ring_capture_rate_hz(rate), half, frequency_mhz);
    if (!send_text(text)) {
        free(ws);
        return true;
    }

    int64_t start = esp_timer_get_time(), last_yield = start, acquiring = 0;
    uint32_t snapshots = 0, looks = 0, seq = 0, status = 0;
    unsigned held = 0;
    spectrum_dc_t dc = {0};
    while (!ms || esp_timer_get_time() - start < (int64_t)ms * 1000) {
        if (burst_serial_stop_requested()) break;
        unsigned elapsed;
        int64_t asked = esp_timer_get_time();
        if (acquire(n * dwell, rate, &elapsed)) { status = 1; break; }
        acquiring += esp_timer_get_time() - asked;
        bool ok = true;
        for (unsigned part = 0; part < dwell; part++) {
            if (!ring_capture_look_codes(words + part * n, n, half, &dc, ws->peak, part == 0)) {
                ok = false;
                break;
            }
        }
        if (!ok) { status = 1; break; }
        snapshots++;
        pack_record(ws->block + LOOK_HEADER + held * record, half, ws->peak);
        held++;
        /* First bring-up intentionally uses bounded blocking sends, not
         * ESPectra's throughput-optimized overlapping transfer. */
        if (held == LOOK_BATCH) {
            if (!send_block(ws->block, seq++, snapshots, held, half, record)) {
                status = 7;
                held = 0;
                break;
            }
            looks += held;
            held = 0;
        }
        if (esp_timer_get_time() - last_yield >= 100000) {
            vTaskDelay(1);
            last_yield = esp_timer_get_time();
        }
    }
    if (!status && held) {
        if (send_block(ws->block, seq++, snapshots, held, half, record)) looks += held;
        else status = 7;
    }
    snprintf(text, sizeof(text), "LOOKEND %" PRIu32 " %" PRIu32 " %" PRIu32 " %" PRIi64 " %" PRIi64 "\n",
             status, snapshots, looks, esp_timer_get_time() - start, acquiring);
    send_text(text);
    free(ws);
    return true;
}
