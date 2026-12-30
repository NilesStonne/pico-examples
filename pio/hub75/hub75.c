/**
 * Copyright (c) 2020 Raspberry Pi (Trading) Ltd.
 *
 * SPDX-License-Identifier: BSD-3-Clause
 */

#include <stdio.h>

#include "pico/stdlib.h"
#include "hardware/gpio.h"
#include "hardware/pio.h"
#include "hub75.pio.h"

//#include "mountains_128x64_rgb565.h"
//#include "DragonShield.h"
//#include "AnimeGirl.h"
//#include "ZeldaLogo.h"
//#include "rainbowripple_128x64_rgb565.h"
//#include "demovideo.h"
#include "rainbowripple_256x64.h"
#include "demovideo_sq.h"
#include "zeldalogo_sq.h"
//#include "WalkingRobot.h"
//#include "demovideo_overlay.h"

#define DATA_BASE_PIN 0
#define DATA_N_PINS 6
#define ROWSEL_BASE_PIN 18
#define ROWSEL_N_PINS 5
#define CLK_PIN 13
#define STROBE_PIN 6
#define OEN_PIN 7

#define WIDTH 256//128
#define HEIGHT 64

static inline uint32_t gamma_correct_565_888(uint16_t pix) {
    uint32_t r_gamma = pix & 0xf800u;
    r_gamma *= r_gamma;
    uint32_t g_gamma = pix & 0x07e0u;
    g_gamma *= g_gamma;
    uint32_t b_gamma = pix & 0x001fu;
    b_gamma *= b_gamma;
    return (b_gamma >> 2 << 16) | (g_gamma >> 14 << 8) | (r_gamma >> 24 << 0);
}

volatile bool next_img = false;
volatile bool next_frame = true;

bool frame_timer_callback(__unused struct repeating_timer *t)
{
    next_frame = true;
    return true;
}

int64_t next_img_callback(alarm_id_t id, __unused void *user_data)
{
    //printf("Next IMG int");
    next_img = true;
    return 0;
}

typedef struct {
    const uint16_t* imgptr;
    const int frame_count;
    const int frame_delay_ms;
} img_data;

int main() {
    stdio_init_all();
    int frame_count = 0;

    PIO pio = pio0;
    uint sm_data = 0;
    uint sm_row = 1;

    uint data_prog_offs = pio_add_program(pio, &hub75_data_rgb888_program);
    uint row_prog_offs = pio_add_program(pio, &hub75_row_program);
    hub75_data_rgb888_program_init(pio, sm_data, data_prog_offs, DATA_BASE_PIN, CLK_PIN);
    hub75_row_program_init(pio, sm_row, row_prog_offs, ROWSEL_BASE_PIN, ROWSEL_N_PINS, STROBE_PIN);

    static uint32_t gc_row[2][WIDTH];



    //const uint16_t *img = (const uint16_t*)mountains_128x64;
    //const uint16_t *img = (const uint16_t*)Dragon_Shield_128x64_rgb565;
    //const uint16_t *img = (const uint16_t*)Anime_Girl_128x64_rgb565;
    //const uint16_t *img = (const uint16_t*)zeldalogo_data;
    //const uint16_t *img = (const uint16_t*)rainbowripple_128x64_rgb565_data;
    int current_img = 0;
    int current_frame = 0;
    const img_data imgs[] = {
        {(const uint16_t*)rainbowripple_256x64_data, 0, 0},
        {(const uint16_t*)rainbowripple_256x64_data, 0, 0},
        {(const uint16_t*)zeldalogo_sq_data, 0, 0},
        {(const uint16_t*)demovideo_sq_data[0], 120, -20},
        //{(const uint16_t*)mountains_128x64 , 0, 0},
        //{(const uint16_t*)Dragon_Shield_128x64_rgb565, 0, 0},
        //{(const uint16_t*)Anime_Girl_128x64_rgb565, 0, 0},
        //{(const uint16_t*)zeldalogo_data, 0, 0},
        //{(const uint16_t*)rainbowripple_128x64_rgb565_data, 0, 0},
        //{(const uint16_t*)demovideo_frames_rgb565[0], 191, -10},
        //{(const uint16_t*)WalkingRobot_frames_rgb565[0], 200, -20},
        //{(const uint16_t*)demovideo_overlay_data[0], 192},
    };
    const int IMG_COUNT = sizeof(imgs)/sizeof(img_data);
    const uint16_t *img = imgs[current_img].imgptr;

    const int frame_size = WIDTH*HEIGHT;

    //struct repeating_timer timer;
    struct repeating_timer frame_timer;
    //add_repeating_timer_ms(1000, repeating_timer_callback, NULL, &timer);
    //add_repeating_timer_ms(10, frame_timer_callback, NULL, &frame_timer);

    alarm_id_t next_img_alarm = add_alarm_in_ms(2000, next_img_callback, NULL, false);

    while (1) {
        frame_count++;
        
        if (next_frame)
        {
            next_frame = false;
            if (current_frame<imgs[current_img].frame_count)
            {
                current_frame++;
                img += frame_size;
            }
            else
            {
                //printf("next_img from anim.");
                current_frame = 0;
                cancel_repeating_timer(&frame_timer);
                img = imgs[current_img].imgptr;
                next_img = true;
            }
        }
        if (next_img)
        {
            next_img = false;
            current_frame = 0;
            current_img = (current_img+1)%IMG_COUNT;
            //printf("Selecting img %d",current_img);
            img = imgs[current_img].imgptr;
            if (imgs[current_img].frame_count > 0)
            {
                cancel_alarm(next_img_alarm);
                add_repeating_timer_ms(imgs[current_img].frame_delay_ms, frame_timer_callback, NULL, &frame_timer);
            }
            else
            {
                next_img_alarm = add_alarm_in_ms(2000, next_img_callback, NULL, false);
            }
            //printf("FPS: %d\n",frame_count);
            frame_count = 0;
        }
        for (int rowsel = 0; rowsel < (1 << ROWSEL_N_PINS); ++rowsel) {
            for (int x = 0; x < WIDTH; ++x) {
                gc_row[0][x] = gamma_correct_565_888(img[rowsel * WIDTH + x]);
                gc_row[1][x] = gamma_correct_565_888(img[((1u << ROWSEL_N_PINS) + rowsel) * WIDTH + x]);
            }
            for (int bit = 0; bit < 8; ++bit) {
                hub75_data_rgb888_set_shift(pio, sm_data, data_prog_offs, bit);
                for (int x = 0; x < WIDTH; ++x) {
                    pio_sm_put_blocking(pio, sm_data, gc_row[0][x]);
                    pio_sm_put_blocking(pio, sm_data, gc_row[1][x]);
                }
                // Dummy pixel per lane
                pio_sm_put_blocking(pio, sm_data, 0);
                pio_sm_put_blocking(pio, sm_data, 0);
                // SM is finished when it stalls on empty TX FIFO
                hub75_wait_tx_stall(pio, sm_data);
                // Also check that previous OEn pulse is finished, else things can get out of sequence
                hub75_wait_tx_stall(pio, sm_row);

                // Latch row data, pulse output enable for new row.
                pio_sm_put_blocking(pio, sm_row, rowsel | (100u * (1u << bit) << 5));
            }
        }
    }

}
