I need help installing OrthoRoute (GPU-accelerated PCB autorouter for KiCad) on my Windows machine. It's cloned to C:\Users\Seth\OrthoRoute.

## My setup
- Windows, RTX 3050 6GB VRAM
- Python 3.13
- KiCad 9.0 with IPC API enabled
- NVIDIA driver 591.86, CUDA Version 13.1
- cupy-cuda12x 14.0.1 installed via pip

## The problem
When I run `python main.py` it connects to KiCad but crashes when autorouting with:
```
cuda.pathfinder._dynamic_libs.load_dl_common.DynamicLibNotFoundError: Failure finding "nvrtc*.dll": No such file: nvrtc*.dll
```

CuPy can't find nvrtc*.dll because I only have the NVIDIA driver installed, not the full CUDA Toolkit. The pip package `nvidia-nvrtc-cu12` doesn't have a Windows wheel.

## What I need you to do
1. Figure out the fastest way to get nvrtc64*.dll on this Windows machine — either install the CUDA Toolkit 12.x, find an alternative pip package, or locate the DLL some other way
2. Make sure OrthoRoute can actually use the GPU after the fix
3. Verify it works by running `python main.py` and confirming it connects to KiCad without the nvrtc error

The OrthoRoute repo is at https://github.com/bbenchoff/OrthoRoute
