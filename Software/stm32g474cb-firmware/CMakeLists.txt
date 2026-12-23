cmake_minimum_required(VERSION 3.22)

if(NOT DEFINED CMAKE_TOOLCHAIN_FILE)
  set(CMAKE_TOOLCHAIN_FILE "${CMAKE_CURRENT_SOURCE_DIR}/cmake/gcc-arm-none-eabi.cmake")
endif()

project(stm32g474cb-firmware C ASM)

set(CMAKE_C_STANDARD 11)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

set(FW_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../STM32CubeG4" CACHE PATH "STM32CubeG4 checkout")
set(HAL_DIR "${FW_DIR}/Drivers/STM32G4xx_HAL_Driver")
set(CMSIS_DIR "${FW_DIR}/Drivers/CMSIS")
set(DEVICE_DIR "${CMSIS_DIR}/Device/ST/STM32G4xx")

# HAL modules used by this project. Add more hal_xxx.c files here as needed
# (and enable them in Core/Inc/stm32g4xx_hal_conf.h if they are off).
set(HAL_SOURCES
  ${HAL_DIR}/Src/stm32g4xx_hal.c
  ${HAL_DIR}/Src/stm32g4xx_hal_cortex.c
  ${HAL_DIR}/Src/stm32g4xx_hal_dma.c
  ${HAL_DIR}/Src/stm32g4xx_hal_dma_ex.c
  ${HAL_DIR}/Src/stm32g4xx_hal_exti.c
  ${HAL_DIR}/Src/stm32g4xx_hal_flash.c
  ${HAL_DIR}/Src/stm32g4xx_hal_flash_ex.c
  ${HAL_DIR}/Src/stm32g4xx_hal_gpio.c
  ${HAL_DIR}/Src/stm32g4xx_hal_pwr.c
  ${HAL_DIR}/Src/stm32g4xx_hal_pwr_ex.c
  ${HAL_DIR}/Src/stm32g4xx_hal_rcc.c
  ${HAL_DIR}/Src/stm32g4xx_hal_rcc_ex.c
)

add_executable(${PROJECT_NAME}
  Core/Src/main.c
  Core/Src/stm32g4xx_it.c
  Core/Src/stm32g4xx_hal_msp.c
  ${DEVICE_DIR}/Source/Templates/system_stm32g4xx.c
  ${DEVICE_DIR}/Source/Templates/gcc/startup_stm32g474xx.s
  ${HAL_SOURCES}
)

set_target_properties(${PROJECT_NAME} PROPERTIES SUFFIX ".elf")

target_compile_definitions(${PROJECT_NAME} PRIVATE USE_HAL_DRIVER STM32G474xx)
target_include_directories(${PROJECT_NAME} PRIVATE
  Core/Inc
  ${CMSIS_DIR}/Include
  ${DEVICE_DIR}/Include
  ${HAL_DIR}/Inc
)

target_link_options(${PROJECT_NAME} PRIVATE
  -T${CMAKE_CURRENT_SOURCE_DIR}/STM32G474CBTX_FLASH.ld
  -Wl,-Map=${CMAKE_BINARY_DIR}/${PROJECT_NAME}.map,--cref
  -Wl,--gc-sections
  --specs=nano.specs --specs=nosys.specs
  -u _printf_float
)
target_link_libraries(${PROJECT_NAME} PRIVATE c m nosys)

# .bin and .hex alongside the .elf
add_custom_command(TARGET ${PROJECT_NAME} POST_BUILD
  COMMAND ${CMAKE_OBJCOPY} -O binary $<TARGET_FILE:${PROJECT_NAME}> ${PROJECT_NAME}.bin
  COMMAND ${CMAKE_OBJCOPY} -O ihex   $<TARGET_FILE:${PROJECT_NAME}> ${PROJECT_NAME}.hex
  COMMAND ${CMAKE_SIZE} $<TARGET_FILE:${PROJECT_NAME}>
  WORKING_DIRECTORY ${CMAKE_BINARY_DIR}
  COMMENT "Generating .bin and .hex"
)
