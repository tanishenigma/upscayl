# Upscayl -> Blood parity checklist

Derived from source on branch `blood-rewrite` (Electron app, v3.0.0). Nothing was run: `node_modules` is absent, so no screenshots were taken.

Paths: `E/` = `electron/`, `R/` = `renderer/`, `C/` = `common/`, `RC/` = `renderer/components/`. "LS" = renderer localStorage key. LS values are JSON (jotai `atomWithStorage`) unless noted.

## Proposed module layout

```
blood/
  core/            no UI dependency, unit-testable
    models         built-in/cloud/sd model lists, custom-model scan, model scale
    args           upscayl-bin argv (single, double x2, batch)
    paths          output names, basename/dirname, resource + XDG locations
    engine         spawn, stderr stream, progress/error parsing, stop
    sdcpp          install, server, job script, tile progress
    cutout         withoutbg runner, save/export/handoff file rules
    compose        backdrop, feather, shadow (pixel ops)
    metadata       exiftool copy
    settings       typed store + defaults
    i18n           English-key lookup, {name} placeholders
    history        sqlite schema, queries, thumbnails
    cloud          auth, HTTP, pricing, history
    platform       dialogs (portal), notifications, open/reveal, clipboard, keystore
  app/             pkg/ui only; talks to core through a command/event channel
    main, state (app state + events), theme, widgets/,
    screens/{upscale, remove_background, history, settings, onboarding}, palette
  vendor/          owned by another agent
```

The Electron IPC table maps to two enums, `Command` (app -> core) and `Event` (core -> app). No string channels. Seed code: `spikes/{engine,sqlite,dialog,ui}`.

---

## 1. Core logic

### Models (`C/models-list.ts`, `C/check-model-scale.ts`)
- [ ] Built-in ids/names: `upscayl-standard-4x` "Upscayl Standard" (default), `upscayl-lite-4x` "Upscayl Lite", `high-fidelity-4x` "High Fidelity", `remacri-4x` "Remacri (Non-Commercial)", `ultramix-balanced-4x` "Ultramix (Non-Commercial)", `ultrasharp-4x` "Ultrasharp (Non-Commercial)", `digital-art-4x` "Digital Art", `upscayl-imagine-4x` "Upscayl Imagine" (+ descriptions)
- [ ] `SD_CPP_MODEL_IDS = [upscayl-imagine-4x]` uses sd.cpp, not ncnn
- [ ] Model scale from name (lowercased): contains `x2`/`2x` -> 2, `x3`/`3x` -> 3, else 4
- [ ] Bundled ncnn files: `resources/models/<id>.{bin,param}` (7 models; Imagine is downloaded)

### Engine resources (`E/utils/get-resource-paths.ts`)
- [ ] `upscayl-bin`: packaged `<resources>/bin`, dev `resources/<linux|mac|win>/bin`
- [ ] Models dir: packaged `<resources>/models`, dev `resources/models`
- [ ] Custom model dir used when model id is not built-in (falls back to bundled dir)

### upscayl-bin argv (`E/utils/get-arguments.ts`, `E/utils/spawn-upscayl.ts`)
- [ ] `includeScale = modelScale != scale && !customWidth`; empty strings are removed before spawn
- [ ] Single: `-i <dir/file> -o <out> [-s S] -m <models> -n <model> [-g gpu] -f <fmt> [-w W] -c <compression> [-t tile] [-x]`
- [ ] Double pass 1: `-i <dir/file> -o <out> [-s S] -m -n [-g] -f [-t]` (no `-w`, `-c`, `-x`)
- [ ] Double pass 2: `-i <out> -o <out> [-s S] -m -n [-g] -f [-w] -c [-t] [-x]` (in place; final = scale squared)
- [ ] Batch: `-i <inDir> -o <outDir> [-s S] -m -n [-g] -f [-w] -c [-t] [-x]`
- [ ] tile 0/null omits `-t`; empty gpuId omits `-g`; `ttaMode` -> `-x`

### Output naming
- [ ] Single/double: `<outDir>/<stem>_upscayl_<S>x_<model>.<fmt>`, or `..._<W>px_...` with custom width (`E/commands/{image,double}-upscayl.ts`)
- [ ] Batch: folder `<outDir>/upscayl_<fmt>_<model>_<S>x|<W>px/`, files keep the engine's names
- [ ] Cloud: `<stem>_upscayl_cloud_<S>x_<model>.<fmt>`
- [ ] Path >= 255 chars: error toast on Windows, warning elsewhere; the run continues

### Process control and progress (`E/commands/*-upscayl.ts`, `stop.ts`, `guard-upscayl-handler.ts`)
- [ ] Read stderr only; chunk containing `Error` or `failed` = failure + kill (exit code 0 is not success)
- [ ] Chunk containing `Resizing` -> "finishing touches" event -> UI "Processing the image..."
- [ ] Progress string shown only if 1..9 chars (e.g. `45.00%`); `converting` -> "Scaling and converting image..."; `Successful` -> "Upscayl Successful!" (`R/home.tsx`)
- [ ] Stop: cancel cloud if active; else set `stopped`, kill all children; `stopped` suppresses DONE
- [ ] Any thrown handler error becomes UPSCAYL_ERROR so the UI never hangs
- [ ] Error text classes (`R/home.tsx`): `Invalid GPU` (toast + Copy Error + docs link), `write`/`read` (ignored in batch), `tile size`, `uncaughtException`; all reset images
- [ ] Taskbar progress bar (single/imagine) set 0..1, -1 to clear

### Post-processing
- [ ] Metadata copy (`E/utils/copy-metadata.ts`): exiftool `-overwrite_original_in_place -tagsFromFile src out`; if src path contains `%`, hardlink/copy to `$XDG_CACHE_HOME/upscayl/metadata/run-*` first (other OS: userData/metadata). Failure -> METADATA_ERROR toast, job still succeeds
- [ ] Notification (`E/utils/show-notification.ts`), suppressed by `turnOffNotifications`: "Upscayl"/"Image upscayled successfully!", batch variants, "Upscayl Failure"; icon search list for flatpak/AppImage/deb/win/mac

### Settings store (main-process reads of LS: `E/utils/config-variables.ts`)
- [ ] `lastImagePath` (dialog default), `lastSavedBatchUpscaylFolderPath`, `customModelsFolderPath`, `turnOffNotifications`, `autoUpdate`, `showOnboarding`
- [ ] Main-process store (`electron-settings`, userData/settings.json): `history-folder`, `vibrancy`, and MAS bookmarks `file-bookmarks`, `folder-bookmarks`, `custom-models-bookmarks`, `history-folder-bookmarks`
- [ ] One-time import of existing Chromium localStorage (LevelDB under userData) or an explicit decision to reset

### i18n core (`R/atoms/translations-atom.ts`, `R/locales/*.json`)
- [ ] Key = English text; missing key shows English; `{name}` placeholders replaced after lookup

### IPC inventory (`C/electron-commands.ts`, `E/index.ts`)
Channel string in code is the command name; behaviour listed here, group in brackets.
- [ ] SELECT_FILE [2] image dialog (png jpg jpeg jfif webp, upper/lower), default last path, invalid -> error box, returns path|null
- [x] SELECT_FOLDER [2] directory dialog, returns path|null
- [ ] GET_FILE_SIZE [2] bytes|null for files
- [ ] GET_DROPPED_PATH_TYPE [2] `file`|`directory`|null
- [ ] UPSCAYL [2] / UPSCAYL_DONE, _PROGRESS, _WARNING, _ERROR, SCALING_AND_CONVERTING, METADATA_ERROR [2]
- [ ] STOP [2]; LOG [2] (core log line -> UI log buffer); OS [2]
- [ ] PASTE_IMAGE [2] payload {name, path, extension(png|jpg|jpeg|webp), encodedBuffer b64}; writes file; SUCCESS(path)/ERROR(msg)
- [ ] OPEN_FOLDER, SHOW_IN_FOLDER (absolute paths only) [2]
- [ ] ONBOARDING_COMPLETE (restore window buttons, maximize), QUIT_APP [2]
- [ ] FOLDER_UPSCAYL(_PROGRESS,_DONE), DOUBLE_UPSCAYL(_PROGRESS,_DONE) [3]
- [ ] GET_IMAGE_PATHS -> IMAGE_FILES_LIST (jpg jpeg png webp avif jfif, non-recursive) [3]
- [ ] SELECT_CUSTOM_MODEL_FOLDER, GET_MODELS_LIST -> CUSTOM_MODEL_FILES_LIST [3]
- [ ] SET_VIBRANCY, GET_GPU_INFO, GET_APP_VERSION ("<ver> FOSS|MAC-APP-STORE") [3]
- [ ] REMOVE_BACKGROUND(_PROGRESS,_DONE,_ERROR,_STOP), SAVE_/EXPORT_REMOVE_BACKGROUND, PREPARE_REMOVE_BACKGROUND_HANDOFF [4]
- [ ] GET_/DELETE_HISTORY_*, HISTORY_ENTRIES_ADDED, GET_/SELECT_/OPEN_HISTORY_FOLDER [5]
- [ ] CLOUD_UPSCAYL, GET_CLOUD_HISTORY, DOWNLOAD_CLOUD_RESULT, generate-pkce-challenge, get-desktop-user, open-cloud-page, logout-desktop, watch-desktop-credits/desktop-credits [5]
- Declared but unused (do not port): HISTORY_ENTRY_ADDED, UPSCAYL_VIDEO*, FFMPEG_VIDEO*

## 2. Upscale slice

### Window and shell (`E/main-window.ts`, `R/home.tsx`, `RC/sidenav.tsx`)
- [ ] 960x720, min 760x640, centered, bg `#171717`, no menu bar; maximized unless onboarding shows
- [ ] External links open in system browser
- [ ] Side rail: Home, Remove background, History, Search, Settings, account; collapsed 62px / expanded; screens slide vertically (off with reduced motion)
- [ ] Loading logo; error boundary/error page (`R/error-boundary.tsx`, `error-page.tsx`)
- [ ] Toasts top-right with actions; tooltips
- [ ] Sidebar header (logo, version, repo link), collapses when steps scroll >= 24px (`RC/header.tsx`, `RC/sidebar/index.tsx`)

### Steps panel (`RC/sidebar/upscayl-tab/upscayl-steps.tsx`, `RC/steps/step-parts.tsx`)
- [ ] Local/Cloud tabs (Cloud locked until login; disabled while running) [cloud in 5]
- [ ] Step 1: dropzone with menu Upload Image / Choose Folder; click to browse; drop file or folder; selected-image card (thumb, name, WxH, size)
- [ ] Step 2: model picker button (thumbnail, name, description); Double Upscayl switch; SAVE IMAGE AS tabs PNG/JPG/WEBP
- [ ] Image scale control (see Settings)
- [ ] Step 3: Set Output Folder button ("Not Selected" / "Defaults to Image's path"), basename + full path
- [x] Step 4: "Upscayl 🚀" / STOP; output resolution shown (`use-upscayl-resolution.ts`: W*S, or W*S*S for double; with custom width the height follows ratio)
- [ ] Guards: no image -> "Please select an image to upscale"; no output folder -> "Please select an output folder first"

### Select and load (`R/home.tsx`, `R/lib/valid-formats.ts`)
- [x] Valid: png jpg jpeg jfif webp, else "Invalid Image" toast and reset
- [x] Selecting/dropping a file sets output dir to its folder unless `rememberOutputFolder`
- [ ] Drop on empty viewport; double-click empty viewport opens picker
- [ ] Paste image (needs output folder): writes `<out>/.temp-H-M-S-<name>` then loads it (`RC/main-content/index.tsx`)

### Run single image
- [ ] Payload fields: imagePath outputPath model gpuId scale saveImageAs overwrite compression customWidth useCustomWidth tileSize ttaMode copyMetadata keepModelMinutes (noImageProcessing is sent but unused)
- [ ] If output exists and not overwrite: return it immediately (no history entry, no notification)
- [ ] Stats update on start/done (`userStats`)

### Upscayl Imagine / sd.cpp (`E/utils/{sd-cpp,sd-server,run-sd-cpp}.ts`)
- [ ] Data root `userData/sd-cpp/{engine,upscale.dgl,Kandinsky-ImageSR-2.0/{vae,transformer}/diffusion_pytorch_model.safetensors}`
- [ ] Confirm dialog "about 8 GB of downloads" (Download/Cancel)
- [ ] Engine: GitHub `leejet/stable-diffusion.cpp` release `master-1266-da36a8e`, zip per darwin-arm64 / win32-x64 / linux-x64 (unzip / tar, chmod 755); other platforms error
- [ ] Script: raw GitHub `dgl-templates/kandinsky_imagesr/upscale.dgl` at `da36a8e`; weights: HuggingFace `kandinskylab/Kandinsky-ImageSR-2.0` rev `8c24b59ae1c5…`; `.part` then rename, percent progress, stoppable
- [ ] Job script rewrite: `dit_path vae_path input_path output_path upscale_4x`, add `quality = max(1,100-compression)` to `image::save`
- [ ] `sd-server --listen-port <free> --api-key <uuid> --model-dir <root> --output-dir <tmp>/upscayl-imagine`; `GET /sdcpp/v1/dgl/scripts` (ready), `POST /sdcpp/v1/dgl/jobs {source}`, `GET /sdcpp/v1/jobs/{id}` every 500 ms; Bearer key; 127.0.0.1
- [ ] Factor 4 if scale>2 else 2; tiles: side=1024/factor, stride=3*side/4; progress = count of `vae_decode completed` / tiles, cap 99%
- [ ] Keep server `keepModelMinutes` (0 = kill now); kill on failure and on quit

### Viewport (`RC/main-content/*`)
- [ ] Empty state card ("No image loaded" / "Select a Folder", "Supports: PNG, JPG, JPEG, WEBP")
- [ ] Image viewer, contain fit, zoom anchored at pointer; dimmed while processing
- [ ] Toolbar (hidden while processing): Slider View, Lens View (need result), Zoom, Full screen, Your activity, Send to Remove Background [4], Reset Image; auto-hides in lens view
- [ ] Zoom 100..1000 %, slider step 10, +/- 50, click resets to 100
- [ ] Before/after slider with "Original"/"Upscayled" labels (+ dimensions, scale when full screen)
- [ ] Lens: 48px lens, 192px previews (4x), side by side Original/Upscayled
- [ ] Progress bar: percent, stop; holographic loader and reveal effect (`holographic-loader.tsx`, `holographic-shader.ts`)
- [ ] Activity drawer (`stats-overview.tsx`, `info-drawer.tsx`): Total Upscayls, Images, Batches, Double, Average/Last duration, Last Used At

### Onboarding (`RC/onboarding/*`), LS `showOnboarding` (string "false" when done)
- [ ] 4 steps: Welcome (compare demo), Features, Preferences (Language, Light/Dark, auto update, contributions), Ready
- [ ] Skip for now, Back, Continue / "Let’s go" / "Hit it!"; macOS first step offers Quit; Escape does not close

### Keyboard shortcuts
| Keys | Action | Source |
|---|---|---|
| Ctrl/Cmd+K | command palette | `RC/command-palette.tsx` |
| Up/Down, Ctrl+P/N, Enter | palette navigation | same |
| Ctrl/Cmd+, | settings | `RC/sidebar/settings-tab/index.tsx` |
| Ctrl/Cmd+V | paste image | `RC/main-content/index.tsx` |
| Escape | close batch drawer [3] / dialogs | same |
| Enter, Left, Right | onboarding | `RC/onboarding/onboarding-dialog.tsx` |
| Space (hold) | peek original, cutout view [4] | `RC/remove-background/index.tsx` |
| R | run background removal when ready [4] | same |

- [ ] All of the above. Not wired (skip): `d` theme toggle (`RC/theme-provider.tsx`), Ctrl+B (`ui/sidebar.tsx`)

## 3. Batch, double, custom models, settings, themes, languages

### Batch (`E/commands/batch-upscayl.ts`, `RC/main-content/index.tsx`)
- [x] Folder via picker or drop; output dir defaults to that folder; turns double off
- [ ] Thumbnail strip (collapsible under `xl`), "N images", Clear All, select to compare (match by stem), failed ones disabled, "Open folder" when done
- [x] Progress counts `Successful` lines ("Batch Upscayl In Progress:")
- [ ] mkdir output; no overwrite check; errors -> "encountered some errors" notification; copy metadata for matching names; one history batch

### Double
- [ ] Two passes, "Pass {pass}" counter (increments on `0.00%`); DONE delayed 500 ms; no overwrite check; metadata + history on pass 2

### Model picker and custom models (`RC/sidebar/upscayl-tab/*`, `E/utils/get-models.ts`)
- [ ] Dialog (min 744x432, resizable): search, filter All/Built-in/Custom, list, details, Before/After preview from `R/public/model-comparison/<id>/{thumbnail,before,after}.webp`, zoom dialog, Cancel/confirm
- [x] Custom folder must be named `models`; ids = stems of `.param`/`.bin`; else error box; reloaded at startup
- [x] "Imported custom model" description; link to `github.com/upscayl/custom-models`

### Settings (dialog `RC/sidebar/settings-tab/`; categories Appearance, AI Models, Image Settings, System, Logs, Help)
| Setting | Default | LS key | Notes / source |
|---|---|---|---|
| Language | `en` | `language` | `language-switcher.tsx` |
| Expanded Mode | false | `sidenavExpanded` | rail and history labels |
| Reduce Animations | OS reduced-motion | `reduceAnimations` | |
| Theme | `upscayl` | `theme` (raw), `theme-mode` (raw) | `select-theme.tsx` |
| GPU ID | "" | `gpuId` | free text; also written raw by `ai-models-section.tsx` |
| Custom tile size | null (0 = auto) | `tileSize` | `input-tile-size.tsx` |
| TTA Mode | false | `ttaMode` | |
| Keep Imagine loaded | 5 min | `keepModelMinutes` | 0..25 |
| Custom models folder | null | `customModelsPath` | |
| Save image as | png | `saveImageAs` | png/jpg/webp |
| Copy metadata | false | `copyMetadata` | enabling with non-JPG asks Keep {format} / Change to JPG |
| Image scale | "4" | `scale` | presets 1 2 4 8 16 (8, 16 red), Custom integer 1..16; disabled by custom width |
| Custom output width | off / 0 | `useCustomWidth`, `customWidth` | labelled "requires restart" |
| Compression | 0 | `compression` | 0..100 |
| Save output folder | false | `rememberOutputFolder`, path in `savedOutputPath` (null) | off clears path |
| History folder [5] | XDG data/upscayl | store `history-folder` | |
| Overwrite | false | `overwrite` | |
| Turn off notifications | false | `turnOffNotifications` | |
| Auto update | true | `autoUpdate` | |
| Help improve (analytics) | true | `enableContribution` | |
| Reset Upscayl | - | clears LS | alert: restart |
| Double Upscayl | false | `doubleUpscayl` | steps panel |
| Model | upscayl-standard-4x | `selectedModelId` | |
| Lens size | 100 | `lensSize` | stored, lens uses constants |
| Dialog sizes | {} | `dialogSizes` | `ui/dialog-resize.tsx` |
| Recent backdrops [4] | [] | `removeBackgroundRecentColors` | max 3 |
| Stats | zeros | `userStats` | totalUpscayls, doubleUpscayls, batchUpscayls, imageUpscayls, averageUpscaylTime, lastUpscaylDuration, lastUsedAt |
| Unused/hidden | | `showSidebar`, `noImageProcessing`, `dontShowCloudModal`, `news`, `showNewsModal` | do not need UI |

- [ ] Every row above
- [x] System info block (platform, release, arch, CPU, count, GPU) (`system-info.tsx`)
- [ ] Logs: list, copy logs ("COPIED ✅" 2 s), "No logs to show" (`log-area.tsx`; `sendToTermbin` in `logs-section.tsx` is unused)
- [ ] Help: docs link `docs.upscayl.org`, Donate `buymeacoffee.com/fossisthefuture`; MAS only: email-developer mailto

### Command palette (`RC/command-palette.tsx`)
- [ ] Navigation (Home, Remove background), Actions (Select Image, Select Folder), Quick Toggles (Expanded Mode, Reduce Animations, Double, TTA, Overwrite, Remember Output Folder, Notifications, Auto Update), Settings categories + each setting (scroll + highlight)
- [ ] All space-separated terms must match label/group/keywords

### Themes (`RC/theme/*`, `R/styles/{themes,upscayl-theme,globals}.css`)
- [x] 12: Upscayl (dark, glass), Light, Dark, Claude, Rose Bloom, Catppuccin Mocha, Tokyo Night Day (light), Tokyo Night, Gruvbox, Nord, Everforest, Solarized Light (light); CSS variables -> colour tokens (convert from CSS colour spaces)
- [ ] Preview cards; macOS vibrancy for upscayl/light only (window bg transparent, pinned appearance)
- [ ] Fonts `R/fonts/`, DM Sans, Bebas Neue; animated icons (`RC/animated-icons.tsx`) with static fallback

### Languages
- [x] 17 selectable: ar en tr ru uk ja zh es fr de vi pt ptBR(`pt-br.json`) id caVAL(`ca-val.json`) hu pl
- [x] `it.json`, `ms.json`, `th.json` exist but are not selectable
- [ ] Some strings are hard-coded English (history filters, model filter, "N images", "Clear All")

### Updates and telemetry
- [ ] Auto update (packaged, non-MAS): GitHub `upscayl/upscayl`; dialog Install / No Thanks / Release Notes (`E/commands/auto-update.ts`). Decide replacement and whose repo
- [ ] PostHog `us.i.posthog.com` (key in `RC/posthog-provider-wrapper.tsx`), events `app_launched`, `model_selected`; off when contributions disabled. Decide whether the fork keeps it
- [ ] Cloud waitlist modal (hidden: `SHOW_UPSCAYL_CLOUD_INFO=false`): skip
- Dead components, skip: news modal, footer, app-sidebar/nav-user/nav-main, more-options drawer, reset-button

## 4. Background removal and editor

### Engine (`E/utils/remove-background.ts`, `E/commands/remove-background.ts`)
- [ ] `withoutbg-mnn --input <abs> --output <abs> --model <withoutbg.mnn> --json`
- [ ] stdout JSON lines: `{event:progress, stage: loading-model|removing-background|saving}`, `{event:error, code, message}`, `{event:result, output, width, height}`; bad JSON or different output path = failure
- [ ] Binary/model search: `WITHOUTBG_ROOT` (dev), `<resources>/withoutbg`, `../unbackground/withoutbg-mnn`; subpaths `native/<platform-arch>`, `bin`, `build/native`, etc. Repo ships only a README
- [ ] Output `$XDG_DATA_HOME|~/.local/share/upscayl/remove-background/upscayl-without-background-<uuidv4>.png` (other OS: userData)
- [ ] One job; a new request cancels and waits; `runId` filters stale events; cancel deletes partial output
- [ ] History entry on success

### Screen (`RC/remove-background/{index,parts}.tsx`)
- [ ] States empty/ready/processing/complete/error; single file only (folders refused); drop, browse, "Send to Remove Background" hand-in
- [ ] Info: name, location, dimensions, size, format, megapixels, status; stage text; tips; offline note; error card with Try again / Choose another; Start over; STOP
- [ ] Cutout view and Slider view; Show Original toggle; zoom 100..1000 with drag pan (clamped); checkerboard for alpha; mascot eyes follow pointer
- [ ] Backdrop: alpha, `#09090B #FFFFFF #F3EFE8 #18181B #14261C #17235E`, custom picker (area, hue, hex, eyedropper), 3 recents
- [ ] Edge feather 0..10 px
- [ ] Drop shadow: off; opacity 35, blur 40, offset 20 (each 0..100); reach = 6% of min side (`drop-shadow.ts`)

### Compose (`compose-cutout.ts`, `compose-worker.ts`)
- [ ] Order: draw, alpha multiply by blurred copy (feather, destination-in), shadow, backdrop behind; preview max side 1600, export full size; PNG; off UI thread

### Save / export / handoff (`E/utils/cutout-files.ts`, `use-cutout-save.ts`; tests in `tests/cutout-*.test.mjs`)
- [ ] Autosave untouched cutout to output folder as `<stem>-no-background.png`; "Save" after edits; "Unsaved changes" / "Saved to {folder}"
- [ ] Never overwrite others: temp + hardlink (copy on FAT), ` (n)` suffix up to 1000, 255-byte names; replace own previous save only if dev/ino/size/mtime unchanged
- [ ] Validate: source must be a generated cutout, data is PNG <= 512 MiB, filename has no separators, output dir exists
- [ ] Export PNG: save dialog in Downloads, overwrite confirm; "Exported {file}" + Show in folder
- [ ] Send to Upscayl: rendered `userData/cutout-handoffs/handoff-<pid>-<uuid>.png`, output folder not changed to it, warn if JPG output; refuse while upscaling; stale files of dead pids cleaned at start unless in history
- [ ] Run tests' cases as Blood tests

## 5. History and cloud

### Database (`database/{index,migrations,history}.ts`)
- [ ] `userData/data/history.db`, WAL, foreign_keys, `user_version=1`
- [ ] `runs(id, kind upscale|bg_remove, input_path, input_sha256, output_path UNIQUE, thumb_path, settings JSON, batch_id, parent_run_id, created_at ms)` + 4 indexes
- [ ] settings JSON: `entryKind, model, scale, saveImageAs, cloudTaskId`; upsert on output_path
- [ ] Batch rows paired input/output by stem, one uuid batch_id, sha256 4 at a time (`E/utils/history.ts`)
- [x] Page query: 20 per page, filters all/upscayl/batch-upscayl/remove-background, batch collapsed to first row with count, newest/oldest
- [x] Delete single / batch / all (rows only, never files)
- [ ] History folder: default XDG data `upscayl` (other OS: appData); picker, open (the DB does not move with it)

### Thumbnails (`E/utils/history-thumbnail.ts`)
- [ ] 768 px inside, EXIF rotate, webp q90, LRU 128 keyed path+mtime+size, one decode at a time; missing file state

### History screen (`RC/history/*`)
- [ ] Filter tabs Cloud/All/Upscayl/Batch/Background Remove; sort; Clear all (confirm dialog); pager Back/Next; loading, empty, error+Try again
- [ ] Card: thumbnail, date `DD.MM.YYYY`, kind, batch count; open image, show in folder, remove; "File not found"
- [ ] Batch opens sub-grid; viewer dialog with slider/lens, "Choose original to compare"/"Change original"; refresh on HISTORY_ENTRIES_ADDED

### Cloud (`E/utils/{firebase,auth-persistence}.ts`, `E/commands/{generate-pkce-challenge,cloud-upscayl,cloud-history}.ts`, `C/calculate-image-credits.ts`)
- [ ] Firebase project `upscayl-cloud` (packaged) / `upscayl-cloud-dev`; web API keys in `firebase.ts`; web origin `https://upscayl.org` / `http://localhost:3000`
- [ ] Login: loopback `127.0.0.1:<port>/callback`, open `/desktop/connect?redirect_uri&state&code_challenge&code_challenge_method=S256`; strict state/host/code checks; 5 min timeout; `POST https://us-central1-<project>.cloudfunctions.net/desktopExchange {data:{code,code_verifier,redirect_uri,platform}}` -> customToken -> Identity Toolkit sign-in + token refresh
- [ ] Session encrypted with OS keystore `userData/firebase-<sha256(key)>.enc` (0600); memory only if no real keystore (warn); niri uses gnome-libsecret
- [ ] Firestore: listen `desktopSessions/{claim desktopSessionId}` (revoked/deleted -> sign out); listen `users/{uid}` for credits/plan/planAction; logout sets status revoked (3 s cap)
- [ ] Open pages only `/dashboard /account /pricing /pricing?tab=payg`
- [ ] `POST /startTask` multipart {userId, model, enhanceFace, restoreDetails, scale 1..16, saveImageAs, compression, file}; single PNG/JPG/WebP <= 30 MiB; `POST /getTaskStatus {data:{userId,taskId}}` every 2.5 s until PROCESSED | PROCESS_FAILED | UPLOAD_FAILED; 15 min timeout; https download, no redirect, magic check, temp then rename/exclusive copy
- [ ] Cloud models: standard, lite, digital-art, digital-art-plus, quick-clear, crystal-plus, clear-boost, natural-max, natural-plus, nature-boost, pure-boost, texture-boost (all `-4x`)
- [ ] Face Refinement / Detail Recovery Off/Pro/Max (paid only); credits: 1 (>256 MP: 3, >512 MP: 6; lite/quick-clear 2, 3) + pro 1 / max 2; MP capped by plan limit (16, trial 64, paid 256, business 512, or override)
- [ ] Cloud refuses batch and custom width; "Stop waiting" warns task may still use credits
- [ ] Cloud history: Firestore `users/{uid}/tasks`, expired=false, isUrl=false, status in 3, createdAt desc, 12/page cursor; download via save dialog `<name>_upscayl_cloud.<ext>`
- [ ] Account menu: avatar, plan, credits, Get More, Dashboard, Account, Upgrade/Fix Payment/Manage, Log In/Out
- [ ] `apis/` and `docs/openapi.yaml` describe a public API (`api.upscayl.org`) the app does not call; `R/lib/firebase.ts` waitlist is unused

## Porting hazards
1. Linux drag and drop is unsupported by `pkg/ui` 0.0.28 (`spikes/ui/FINDINGS.md`); needs a C patch. Paste of image data also needs checking.
2. No browser: canvas compose (blur, shadow), WebP/JPEG/PNG codecs, thumbnails, shaders, animations, CSS themes must be rebuilt. Full-res uploads hit image caps (32 MP default, 67 MP ceiling).
3. Text: Arabic shaping/RTL and CJK glyph coverage for 17 languages.
4. Dialogs: portal shim has no save dialog, default folder or message boxes yet.
5. Cloud: no Firebase SDK; auth REST, token refresh, Firestore listeners (REST polling or gRPC), HTTPS/multipart, keystore.
6. exiftool, unzip and `withoutbg-mnn` are external; withoutbg is not in the repo.
7. Existing user data: localStorage is in Chromium LevelDB; userData path (`~/.config/Upscayl`, verify) must match for history.db and sd-cpp.
8. Engine quirks: success judged by stderr text; `read`/`write` substring matching misfires easily.
9. Upstream behaviour that looks wrong; decide keep or fix: batch metadata copy matches output name to input (misses when format differs); `batchUpscayls = doubleUpscayls + 1` (`sidebar/index.tsx`); pasted temp files stay in the output folder; `cloudHistoryInputs` filters on a column alias; tile-size clear removes `customWidth`.
10. Spikes warn Clang 23.1.5 miscompiles at -O2/-O3; Blood 0.0.28 is pre-alpha.
