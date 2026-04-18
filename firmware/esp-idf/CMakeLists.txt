# Icarus v2.0 — ESP-IDF Firmware
# ESP32-P4 Main Orchestrator
# Three-brain architecture: ESP32-P4 (orchestrator) + Coral TPU (inference) + ECP5 FPGA (audio DSP)

cmake_minimum_required(VERSION 3.16)

set(EXTRA_COMPONENT_DIRS "${CMAKE_CURRENT_SOURCE_DIR}/components")

include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(icarus-monika)
