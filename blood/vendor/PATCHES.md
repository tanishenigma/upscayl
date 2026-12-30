# Vendored Blood packages

Upstream: https://github.com/anomalyco/blood.git, tag `v0.0.28`, `pkg/{abi,color,gpu,motion,ui,image}`.
License: `LICENSE` (MIT), `THIRD-PARTY-NOTICES.md`, `UNICODE-LICENSE.txt` (from the 0.0.28 release).
Vendored because a fetched `ui` cannot use a wgpu-native installed outside `/usr/local`.

## Local changes
1. Removed `ui/examples` and `ui/terminal` (unused).
2. `verify` test dependency in `ui` and `image` uses `source: .Blood` (locked in `../package.lock`).
3. Wayland file drag-and-drop:
   - `ui/drop.blood`, `ui/drop_tests.blood` (new): `ui.DropHost`, `ui.FileDrag`, `Window.file_drag`, `parse_uri_list`.
   - `ui/linux/wayland_linux.c`: accept `text/uri-list`, read it on drop, queue enter/leave/drop,
     `blood_ui_drag_take`; `wl_data_device_manager` bound at version 3 (was 2).
   - `ui/ui_host_abi.h`: wake events 22-24. `ui/ui_inbox.h`: never dropped. `ui/linux/wayland_stubs.c`: no-op elsewhere.

## Using file drop
    provide { std.sys.Host, ui.WindowHost, ui.DropHost } { run() }
    // after each sh.poll_inputs_with(..):
    while sh.file_drag() is .Some(d) { /* .Enter, .Leave, .Drop { paths }; then w.invalidate() */ }

See `../examples/drop_probe/`.

## Limits
Wayland only (not X11/XWayland, macOS, Windows). Not delivered through `ui.app.Runner`.
No drop position. The drop is read on the UI thread (500 ms hard cap, 4 MiB).

## Build
    . blood/env.sh && cd blood && blood build app.main -o build/drop_probe
Override `BLOOD_HOME` / `WGPU_PREFIX` before sourcing if installed elsewhere.
