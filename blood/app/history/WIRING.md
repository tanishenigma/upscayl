# Wiring the history screen into the app

Packages: `history` (`core/history`: database, thumbnails, folders) and
`history_view` (this folder). Both are workspace members with their own
manifests; `app` does not pick them up until it depends on them.

## app/package.blood deps

    Dep { name: "history", caps: [.Clock, .Fs, .Random, .Stdio] }
    Dep { name: "history_view", caps: [.Clock, .Fs, .Random, .Stdio] }
    Dep { name: "sql.sqlite", source: .Blood, caps: [.Clock, .Fs, .Random, .Stdio] }
    Dep { name: "sql", source: .Blood, caps: [.Clock] }

The `bsqlite` grant is already in `workspace.blood`.

## State and messages

    Msg:    History(history_view.Msg),
    State:  history: history_view.Screen = history_view.Screen {},  history_open: bool = false,
    update: .History(m) => history_view.update(mut s.history, m),

Showing the screen (rail "Log" button): set `history_open` and call
`history_view.refresh(mut s.history)`.

## Draw (the one entry point)

In place of sidebar + viewport:

    history_view.view<Msg>(s.history, mut v, width, height, |m| Msg.History(m))

## Database (in `run`, around the window loop)

    // config = the XDG_CONFIG_HOME value already computed in `paths()`
    let db = history.db_path(config)
    std.sys.Fs.make_dir_all(core.paths.directory(db))?
    provide { sql.sqlite.Open(db, .{}) } {
        history.migrate()?
        // window loop
    }

The loop needs `sql.Db` and `sql.sqlite.Sqlite` in its `needs` row. This is the
fork's own database (`~/.config/upscayl-blood/data/history.db`), not the
Electron app's.

## Loop

    let hist = history_view.links()
    let decoder = fork { history_view.decode_worker(hist.jobs, hist.done) }   // in the scope
    // each turn:
    if history_view.pump(mut sh, mut app.state.history, hist) { w.invalidate() }
    // shutdown:
    hist.jobs.close()
    decoder.join_ok()
    // after the scope:
    history_view.close_links(move hist)
    history_view.release(mut sh, mut app.state.history)

"Choose original": when `app.state.history.wants_original` is true, run the
file picker and pass the path to `history_view.set_original(mut s.history, path)`;
on cancel set `wants_original = false`.

Card dates are UTC unless `history.utc_offset_ms` is set.

## Recording finished jobs

    history.record(history.NewRun {
        kind: "upscayl",            // double-upscayl, batch-upscayl, remove-background
        input_path: input, output_path: output,   // folders for batch-upscayl
        model, scale, save_as,      // leave empty for remove-background
    }, now_unix_ms)?
    history_view.refresh(mut s.history)

`now_unix_ms` must be wall-clock time, not `ui.WindowHost.now_ns()`. `record`
reads and hashes the input files on the calling thread.

## History folder setting

    history.folder(settings.historyFolder, xdg_data_home, home)   // effective path
    history.open_folder(dir)?                                     // "Open" button

The picker is the app's folder picker, saved to `settings.historyFolder`. The
database does not move with it.
