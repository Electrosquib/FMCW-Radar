# STM32G474CB bare-metal template (VS Code + CMake + Ninja + HAL)

- MCU: STM32G474CBTx (Cortex-M4F, 128 KB flash, 96 KB SRAM + 32 KB CCM)
- Firmware: STM32CubeG4 (`../STM32CubeG4/Drivers`) — CMSIS + HAL/LL
- Toolchain: Arm GNU `arm-none-eabi-gcc` 9.3.1 (from PATH / `%LOCALAPPDATA%\Arm\bin`)
- Build: CMake + Ninja (`cmake -S . -B build -G Ninja && cmake --build build`)
- Debug / flash: OpenOCD + ST-Link (Cortex-Debug)
- Simulator: Renode 1.17.1 (`%LOCALAPPDATA%\Programs\renode\renode_1.17.1-portable`)

## VS Code

Open this folder in VS Code:

- **Build**: `Ctrl+Shift+B` (task "Build (CMake)"), or CMake Tools' build button.
- **Flash**: `Ctrl+Shift+P` → *Tasks: Run Task* → "Flash (ST-Link via OpenOCD)" (ST-Link probe on SWD).
- **Debug**: F5 → "Debug (ST-Link / OpenOCD)". Peripheral registers come from `STM32G474.svd`.
- **Simulate**: F5 → "Debug in simulator (Renode)" (starts Renode + builds first).
- **Watch the flow live**: task "Simulator: start (Renode GUI)" — Renode window opens, firmware
  free-runs, the console scrolls every GPIOA/RCC register access.
- **Headless trace**: task "Simulator: trace 1 s (headless)" — prints the same trace in the
  terminal, no GUI (`python sim/verify.py [seconds]`, exit 0 = GPIO activity seen).
- **Stop simulator**: task "Simulator: stop (Renode)".

## Simulator (Renode)

`sim/stm32g474cb.repl` describes the STM32G474CB: 128 KB flash @ `0x08000000`, 96 KB SRAM,
32 KB CCM, Cortex-M4F + NVIC/SysTick (170 MHz), GPIO A–G, USART1–3/LPUART1, SPI1, FDCAN1,
ADC1, IWDG, DWT, plus stubs for the flash controller, RCC (Python model: ready flags
mirrored, no real clock tree), PWR, SYSCFG and DBGMCU. No DMA/timers/HRTIM/I2C yet — add
models to the REPL when the radar firmware needs them.

What you can see in the simulator:

- **Register-level flow**: `sysbus LogPeripheralAccess gpioPortA` in `sim/sim.resc` logs every
  read/write with its register name — the blink shows up as `BitSet` (PA5 set, 0x20) / `Reset`
  (0x200000) writes 250 ms apart. Same for `rcc` (clock enables, PLL flags). Add `usart1`,
  `adc1`, ... to trace other peripherals.
- **VS Code debugger**: breakpoints, stepping, call stack, variables, and the SVD-backed
  peripheral register view work against the simulated CPU over GDB (`localhost:3333`).
- **Renode monitor** (window in the GUI, or telnet on 1234): `peripherals`,
  `sysbus.gpioPortA`, `pause`, `emulation RunFor "00:00:01"`, `sysbus LogPeripheralAccess off`.

Files: `sim/sim.resc` (GUI/free-run + GDB server), `sim/verify.resc` (headless),
`sim/run_sim.py` (detached GUI launcher, waits for GDB port), `sim/verify.py` (headless
trace runner). `build/renode.log` gets the GUI session's console output.

## Where things are

| Path | What |
|---|---|
| `Core/Src/main.c` | Blink on PA5 (Nucleo LED) at 170 MHz, change pin for your board |
| `Core/Inc/stm32g4xx_hal_conf.h` | HAL module enable switches |
| `STM32G474CBTX_FLASH.ld` | 128K flash / 96K RAM + 32K CCM |
| `CMakeLists.txt` | HAL source list — add `hal_xxx.c` here when you enable a new peripheral |
| `STM32G474.svd` | Peripheral register descriptions for the debugger |
| `PERIPHERALS.md` | Pin map, I2C/SPI buses, device addresses, control GPIOs (from `Hardware/FMCW Radar.kicad_sch`) |
| `sim/` | Renode platform + scripts (see Simulator above) |
| `../STM32CubeG4` | Cube firmware (sparse checkout: Drivers/CMSIS, Drivers/STM32G4xx_HAL_Driver, Nucleo template) |

Add HAL modules by listing `${HAL_DIR}/Src/stm32g4xx_hal_<x>.c` in `CMakeLists.txt` and making
sure `HAL_<X>_MODULE_ENABLED` is defined in `stm32g4xx_hal_conf.h`.

## Notes

- GCC 9.3.1 needs `--specs=nano.specs --specs=nosys.specs` (already set); C++ (`newlib-nano`)
  works too — add `CXX` to `project()` if you go that route.
- If flashing fails, check ST-Link is on SWD (not DFU) and `openocd -f interface/stlink.cfg
  -f target/stm32g4x.cfg -c "init; halt; exit"` connects.
