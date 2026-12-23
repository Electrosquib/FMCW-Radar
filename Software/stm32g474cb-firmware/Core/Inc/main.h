#ifndef MAIN_H
#define MAIN_H

#ifdef __cplusplus
extern "C" {
#endif

#include "stm32g4xx_hal.h"

/* Nucleo-G474RE LED is PA5. Change for your own board. */
#define LED_PIN   GPIO_PIN_5
#define LED_PORT  GPIOA

void Error_Handler(void);

#ifdef __cplusplus
}
#endif

#endif /* MAIN_H */
