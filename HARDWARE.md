# Hardware compatibility (design targets, not yet measured)

| Item | Target |
|---|---|
| CPU | 64-bit x86 (amd64 ISO). 32-bit i686 with PAE via `ARCH=i386` (BIOS only). Pre-2005 CPUs without SSE2/PAE are not supported by Debian 12. |
| RAM | 2 GB minimum for the live session in lite mode, 4 GB recommended |
| Boot | UEFI (grub-efi) and legacy BIOS (syslinux) in one hybrid ISO; Secure Boot via signed shim for amd64 installs |
| GPU | Any with Mesa support. Software rendering (llvmpipe) is detected and switches to the lite profile automatically. AMD (amdgpu/radeon) firmware is included. |
| Wi-Fi | Realtek, Atheros, Intel firmware packages included; Broadcom needs extra non-free packages not included |
| Audio | PipeWire with PulseAudio compatibility |

## Performance profiles (`marlo-perf`)
- **full**: blur 8, OpenGL, normal animations
- **balanced**: blur 4, faster animations, file indexing off
- **lite**: no blur/transparency, XRender backend, fastest animations, indexing off

Auto selection: software rendering, under 2 GB RAM, or 2 cores with under 3 GB → lite; under 4 GB RAM or 2 cores → balanced; else full. Override in MARLO Settings → System. These thresholds are reasoned, not benchmarked.
