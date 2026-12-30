# Wiring the background-removal screen

Module `upscayl.cutout`. Nothing outside `app/cutout/` and `core/cutout/` was changed.
The `app` package already has the needed deps (`ui`, `image`, `core`).

## State, message, view

```blood
// State
cut: upscayl.cutout.State = upscayl.cutout.State {},
// Msg (cutout.Msg carries a str, so the app Msg cannot stay @derive(Copy)), or queue it separately
.Cutout { m: upscayl.cutout.Msg }
// update
.Cutout { m } => upscayl.cutout.update(mut s.cut, move m)
// draw, when the background screen is selected; w and h are the space right of the rail
v.scope("cutout", |move m: upscayl.cutout.Msg| -> Msg { .Cutout { m: move m } },
    |mut v| upscayl.cutout.view(s.cut, mut v, w, h))
```

`view` binds `R` (run) and `Space` (toggle original) while it is drawn.

## Threads and loop

```blood
let data = core.paths.xdg(std.sys.Env.var("XDG_DATA_HOME"), home, ".local/share")
let config = upscayl.cutout.Config {
    install: core.cutout.engine.find(
        core.cutout.engine.roots(env("WITHOUTBG_ROOT", ""), p.root), "linux-x64"),
    cutouts: core.cutout.engine.output_dir(data),
    handoffs: "<app data dir>/cutout-handoffs",
    downloads: "$home/Downloads",
}
core.cutout.files.clean_up(config.handoffs, history_paths)   // once, at start
let link = upscayl.cutout.link()
let cut = upscayl.cutout.runner(config)
// in the scope:
let a = fork { upscayl.cutout.engine_worker(link) }
let b = fork { upscayl.cutout.studio_worker(config, link) }
// each loop turn:
if upscayl.cutout.pump(mut sh, mut app.state.cut, mut cut, link) { w.invalidate() }
// on exit, before joining:
upscayl.cutout.close(mut cut, link)
// after the scope:
upscayl.cutout.drain(move link)
```

`run`/`window_loop` need `std.sys.Random` in `needs` (provided by `std.sys.Host`).

## Requests to handle (`app.state.cut.out.pop_front()`)

| `Out` | App does |
|---|---|
| `PickImage` | file picker, then `upscayl.cutout.open(mut s.cut, path)` |
| `PickFolder` | folder picker, then `upscayl.cutout.set_output_dir(mut s.cut, dir)` |
| `SendToUpscayl { path, jpg_warning }` | switch screen, load `path` without changing the output folder; warn if `jpg_warning` |
| `History { input, output, width, height }` | store a `bg_remove` history run |
| `ShowInFolder { path }` | reveal the file (also follows a successful export) |
| `Recents { colors }` | persist as `removeBackgroundRecentColors` |

## Inputs from the app

- Drop, or "Send to Remove Background": `upscayl.cutout.open(mut s.cut, path)`. For a dropped folder, show
  "Drop one image file at a time. Folders are not supported here."
- Keep `s.cut.busy_upscaling` (= upscale running) and `s.cut.output_is_jpg` current.
- At start set `s.cut.recent` from settings and `s.cut.remembered_dir` if "Save output folder" is on.
- Picker results must go to the screen that asked for them.
