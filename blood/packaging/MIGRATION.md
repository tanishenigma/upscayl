# Importing Electron settings and history

Derived from source on `blood-rewrite`. No real user data was read; the on-disk
details of Chromium storage are from general knowledge and need checking against a
throwaway profile before anyone relies on them. No importer exists yet.

## Where the Electron app keeps things (Linux)

`userData` is `$XDG_CONFIG_HOME/Upscayl` (default `~/.config/Upscayl`, from
`productName`). Under Flatpak: `~/.var/app/org.upscayl.Upscayl/config/Upscayl`.

| Data | Location | Format | Effort |
|---|---|---|---|
| Settings, stats, onboarding, theme (renderer) | `userData/Local Storage/leveldb/` | Chromium LevelDB | hard to read directly |
| Main-process settings (`history-folder`, `vibrancy`, bookmarks) | `userData/settings.json` | JSON (`electron-settings`) | easy |
| History | `userData/data/history.db` (+ `-wal`, `-shm`) | SQLite, `user_version = 1`, table `runs` | easy |
| History file copies and thumbnails | `history-folder`, else `~/.local/share/upscayl` | files, referenced by path | reuse in place |
| Cloud login | `userData/firebase-*.enc` | Electron safeStorage | do not import, sign in again |

The Blood port writes `~/.config/upscayl-blood/settings.json`, so both apps can
coexist. Its JSON keys are the upstream names (`core/settings.blood`).

## localStorage

- A packaged build loads the UI with `loadFile`, so the origin is `file://`. A dev
  build uses a dev-server URL, which is a separate origin: ignore it.
- LevelDB key: `_file://`, byte `0x00`, then a string. Strings start with one
  encoding byte: `0x00` UTF-16LE, `0x01` Latin-1. Values use the same scheme.
- Values are mostly JSON (`atomWithStorage`). Some are bare strings, notably
  `theme`, `themeMode`, `gpuId` when set by the settings screen, and
  `showOnboarding`. Try JSON first, fall back to the raw string.
- The directory holds a write-ahead `.log` plus `.ldb` tables that are usually
  Snappy-compressed. The newest sequence number wins and deletions are tombstones.
  Grepping the files gives stale or wrong values.
- Chromium holds a lock while running: require the old app to be closed, and
  work on a copy.

### Options

1. **Export from the Electron side (recommended).** An "Export settings" button
   that writes `JSON.stringify(localStorage)` to a file, and an "Import" action
   here. Small and exact, but needs an Electron release and a user action.
2. **One-off helper using Electron or a Node LevelDB library.** Reliable, but
   ships a JavaScript runtime or needs one on the machine.
3. **Read LevelDB from Blood.** Feasible: log records, table format and Snappy
   decoding, a few hundred lines plus tests. Or FFI to system `libleveldb`, which
   adds a dependency. Chromium's comparator here is the default bytewise one, to
   be confirmed on a test profile.

## Import rules

- Run only on request or on first launch when the Blood settings file is absent.
  Never modify the Electron directory.
- Copy known keys only; keep the Blood default when a value fails to decode.
- Drop `autoUpdate` and `enableContribution` (no updater or analytics here).
  `news`, `showNewsModal`, `language` and similar unknown or unused keys are
  taken only if the Blood settings type has them.
- Check that `customModelsPath`, `savedOutputPath` and `historyFolder` still exist.
  `historyFolder` comes from `history-folder` in `settings.json`, not localStorage.

## History

Feasible with plain SQLite (`spikes/sqlite` is the starting point), once the
history module exists:

1. Copy the database with SQLite's backup API or `VACUUM INTO`, not `cp`, so
   rows still in the WAL are included.
2. Check `PRAGMA user_version` is 1; refuse newer versions.
3. Insert into the Blood database with `INSERT OR IGNORE` on the unique
   `output_path`, remapping `parent_run_id` to the new ids.
4. Keep `thumb_path` and the file paths as they are; skip nothing just because a
   file is missing.

Flatpak users may have sandbox-only paths (`/run/user/.../doc/...`) from portal
file picking; those entries will not resolve outside the sandbox.

## Testing

Create a throwaway profile (`XDG_CONFIG_HOME` pointed at an empty directory),
run the Electron app once, set a few values, and use that as the fixture.
