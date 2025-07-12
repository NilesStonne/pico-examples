/**
 * Copyright (c) 2020 Raspberry Pi (Trading) Ltd.
 *
 * SPDX-License-Identifier: BSD-3-Clause
 */

#include <stdio.h>
#include "pico/stdlib.h"

#define LCD_BACKLIGHT 25

#define H75_R1 2
#define H75_G1 3
#define H75_B1 4
#define H75_R2 5
#define H75_G2 8
#define H75_B2 9
#define H75_E 22
#define H75_A 10
#define H75_B 16
#define H75_C 18
#define H75_D 20
#define H75_CLK 11
#define H75_LAT 12
#define H75_OE 13


void my_gpio_init(void)
{
    gpio_init(LCD_BACKLIGHT);
    gpio_set_dir(LCD_BACKLIGHT, GPIO_OUT);

    gpio_init(H75_R1);
    gpio_set_dir(H75_R1, GPIO_OUT);
    gpio_init(H75_G1);
    gpio_set_dir(H75_G1, GPIO_OUT);
    gpio_init(H75_B1);
    gpio_set_dir(H75_B1, GPIO_OUT);
    gpio_init(H75_R2);
    gpio_set_dir(H75_R2, GPIO_OUT);
    gpio_init(H75_G2);
    gpio_set_dir(H75_G2, GPIO_OUT);
    gpio_init(H75_B2);
    gpio_set_dir(H75_B2, GPIO_OUT);
    gpio_init(H75_E);
    gpio_set_dir(H75_E, GPIO_OUT);
    gpio_init(H75_A);
    gpio_set_dir(H75_A, GPIO_OUT);
    gpio_init(H75_B);
    gpio_set_dir(H75_B, GPIO_OUT);
    gpio_init(H75_C);
    gpio_set_dir(H75_C, GPIO_OUT);
    gpio_init(H75_D);
    gpio_set_dir(H75_D, GPIO_OUT);
    gpio_init(H75_CLK);
    gpio_set_dir(H75_CLK, GPIO_OUT);
    gpio_init(H75_LAT);
    gpio_set_dir(H75_LAT, GPIO_OUT);
    gpio_init(H75_OE);
    gpio_set_dir(H75_OE, GPIO_OUT);
}

void set_display_addr(int address)
{
    gpio_put(H75_A, address&0x01);
    gpio_put(H75_B, (address&0x02)>>1);
    gpio_put(H75_C, (address&0x04)>>2);
    gpio_put(H75_D, (address&0x08)>>3);
    gpio_put(H75_E, (address&0x10)>>4);
}

void display_test(void)
{
    // let's clock out a short sequence and see if we get anything!
    gpio_put(H75_OE,false);
    gpio_put(H75_LAT,false);
    set_display_addr(0);
    gpio_put(H75_CLK,false);
    gpio_put(H75_R1,true);
    gpio_put(H75_R2,false);
    gpio_put(H75_G1,true);
    gpio_put(H75_G2,false);
    gpio_put(H75_B1,true);
    gpio_put(H75_B2,true);
    gpio_put(H75_CLK,true);    
    gpio_put(H75_CLK,false);

    gpio_put(H75_R1,true);
    gpio_put(H75_R2,false);
    gpio_put(H75_G1,true);
    gpio_put(H75_G2,false);
    gpio_put(H75_B1,true);
    gpio_put(H75_B2,true);
    gpio_put(H75_CLK,true);
    gpio_put(H75_CLK,false);
    gpio_put(H75_LAT,false);
    gpio_put(H75_LAT,true);
    gpio_put(H75_OE,true);

}

//sequence should be:

void display_test2(int addr)
{
    gpio_put(H75_OE, 1);
    gpio_put(H75_LAT, 0);

    set_display_addr(addr);

    for (int i = 0; i < 32; i++)
    {

        gpio_put(H75_CLK, 0);
        gpio_put(H75_R1, 1);
        gpio_put(H75_G1, 0);
        gpio_put(H75_B1, 0);
        gpio_put(H75_R2, 1);
        gpio_put(H75_G2, 1);
        gpio_put(H75_B2, 0);
        gpio_put(H75_CLK, 1);

        asm volatile("nop \n nop \n nop");

        gpio_put(H75_CLK, 0);
        gpio_put(H75_R1, 0);
        gpio_put(H75_G1, 1);
        gpio_put(H75_B1, 0);
        gpio_put(H75_R2, 0);
        gpio_put(H75_G2, 1);
        gpio_put(H75_B2, 0);
        gpio_put(H75_CLK, 1);

        asm volatile("nop \n nop \n nop");

        gpio_put(H75_CLK, 0);
        gpio_put(H75_R1, 0);
        gpio_put(H75_G1, 0);
        gpio_put(H75_B1, 1);
        gpio_put(H75_R2, 1);
        gpio_put(H75_G2, 0);
        gpio_put(H75_B2, 1);
        gpio_put(H75_CLK, 1);

        asm volatile("nop \n nop \n nop");

        gpio_put(H75_CLK, 0);
        gpio_put(H75_R1, 1);
        gpio_put(H75_G1, 1);
        gpio_put(H75_B1, 1);
        gpio_put(H75_R2, 0);
        gpio_put(H75_G2, 1);
        gpio_put(H75_B2, 1);
        gpio_put(H75_CLK, 1);
    }
    gpio_put(H75_LAT,1);
    gpio_put(H75_LAT,0);
    gpio_put(H75_OE, 0);

}


int main() {
    my_gpio_init();
    bool LEDState = true;
    stdio_init_all();
    while (true) {
        //printf("Hello, world!\n");
        for (int row = 0; row < 32; row++)
        {
            display_test2(row);
        }
        //sleep_ms(1000);
        LEDState = !LEDState;
        gpio_put(LCD_BACKLIGHT,LEDState);
    }
}
