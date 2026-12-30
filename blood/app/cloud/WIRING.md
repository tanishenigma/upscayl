# Wiring the cloud panel

Nothing outside `app/cloud/` and `core/cloud/` was edited. These steps are not
applied or compiled in the real app.

1. `state.blood`: add `cloud: upscayl.cloud.State = upscayl.cloud.State {}` and
   `Cloud(upscayl.cloud.Msg)` to `Msg` (the inner enum is `Copy, Eq`).
2. `update`: `.Cloud(m) => { sync_cloud(mut s); upscayl.cloud.update(mut s.cloud, m) }`,
   where `sync_cloud` fills `s.cloud.input` (image path and size, output folder,
   scale, format, compression, overwrite).
3. View: where the panel should appear, call the only entry point:
   `upscayl.cloud.draw(s.cloud, mut v, wrap)` with
   `fn wrap(m: upscayl.cloud.Msg) -> Msg { .Cloud(m) }`.
4. `main.blood`: create channels `requests` (`Request`, 0), `replies` (`Reply`, 0),
   `progress` (`str`, 0) and `cloud_stop` (`bool`, 1), and fork
   `upscayl.cloud.worker(core.cloud.Client { cfg: core.cloud.production() }, requests, replies, progress, cloud_stop)`.
   It needs `std.sys.{Fs,Net,Process,Random}` and `std.tasks.Tasks`.
   Use `core.cloud.development()` for unpackaged builds.
5. Send `.Restore` once at start, and `.Refresh` every 30 s or so while signed in
   (stands in for the Firestore listeners: credits and remote sign-out).
6. Each loop turn:
   - move `s.cloud.effects` into `requests`;
   - if `s.cloud.stop`, `cloud_stop.try_send(true)`;
   - `upscayl.cloud.apply(mut s.cloud, reply)` for each reply;
   - for each progress string set `s.cloud.progress`.
7. On quit: send `true` on `cloud_stop`, `requests.close()`, join the worker, then
   `close_drain` all four channels.

`Uploaded { done }` carries the output path and Cloud task id, for the history DB.

## Differences from Electron

- Session is stored by `secret-tool` (libsecret). Without it, memory only.
- Firestore is polled over REST, not listened to.
- History downloads go to the output folder (no save dialog), never overwriting.
- No avatar, thumbnails, local input matching in Cloud history, or translations.
- Needs `curl`, `xdg-open` and `secret-tool` at run time.
