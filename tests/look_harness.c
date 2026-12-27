// SPDX-License-Identifier: GPL-3.0-or-later
/* Test only: link the actual s3_look.c against synthetic acquisitions. */
#include "s3_look.h"
#include "ring_capture.h"
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

static uint32_t words[16380];
static int64_t elapsed;
static unsigned captures, fail_after;
static bool stop_after_capture;

int64_t esp_timer_get_time(void) { return elapsed += 500; }
void vTaskDelay(unsigned ticks) { elapsed += ticks * 1000; }
/* Test-only CRC32, checked against the Python decoder's zlib CRC. */
uint32_t esp_rom_crc32_le(uint32_t seed, const uint8_t *p, uint32_t n) {
    uint32_t crc = ~seed;
    while (n--) {
        crc ^= *p++;
        for (int i = 0; i < 8; ++i)
            crc = (crc >> 1) ^ ((crc & 1) ? 0xedb88320u : 0);
    }
    return ~crc;
}
bool burst_serial_send(const void *data,size_t n) { return fwrite(data,1,n,stdout)==n; }
bool burst_serial_stop_requested(void) { return stop_after_capture && captures >= 1; }
unsigned ring_capture_rate_hz(unsigned rate) { return rate == 6 ? 16000000 : rate == 1 ? 40000000 : 80000000; }
static const char *acquire(unsigned n,unsigned rate,unsigned *time_us) {
    (void)rate;
    if (fail_after && captures >= fail_after) return "ERR capture_timeout\n";
    if (n > 16380) abort();
    captures++;
    *time_us = 12;
    return NULL;
}
bool ring_capture_look_codes(const uint32_t *in,unsigned n,unsigned half,spectrum_dc_t *d,uint8_t *codes,bool first) {
    (void)n; (void)d;
    unsigned part = (unsigned)(in-words) / n;
    for (unsigned j=0;j<2*half+1;j++) {
        uint8_t c = (uint8_t)(40 + (j%7)*2 + part*2);
        if (first || c>codes[j]) codes[j]=c;
    }
    return true;
}
int main(int argc,char **argv) {
#ifdef _WIN32
    _setmode(_fileno(stdout), _O_BINARY);
#endif
    if (argc < 2) return 2;
    if (argc >= 3) fail_after = (unsigned)atoi(argv[2]);
    if (argc >= 4) stop_after_capture = true;
    return s3_look_command(argv[1],2442,acquire,words) ? 0 : 3;
}
