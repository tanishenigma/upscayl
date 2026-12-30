# Icon wiring

API (`upscayl.icons`, visible from `namespace upscayl` with no dep changes):

```
upscayl.icons.view(mut v, key, .Home, 20.0, color)           // icon node
upscayl.icons.button(mut v, key, .Home, 20.0, color, w, h, style, msg)   // replaces button_box
upscayl.icons.spinner(mut v, key, 16.0, color)               // spinning LoaderCircle
upscayl.icons.logo(mut v, key, 44.0)                         // app logo
upscayl.icons.drop_face(mut v, key, 96.0, color)             // Remove-background drop target art
```
`color` is a `ui.Color` (the app's `rgb(hex, a)`). Keys must be unique among siblings, as for any node.

## Native app today (view files as of writing; names, not line numbers)

| Where | Now | Use |
|---|---|---|
| view.blood `rail`: home | "⌂" | `button(.., .Home, ..)` |
| `rail`: bg | "BG" | `.Eraser` |
| `rail`: history | "↺" | `.History` |
| `rail`: settings | "⚙" | `.Settings` |
| `rail`: top, above home (missing) | - | `logo(.., 40.0)` |
| `rail`: bottom, under settings (missing) | - | `.User` (account menu) |
| `rail` expanded (`sidenavExpanded`) | label only | `row` with `view(icon)` + `text(label)`, `v.on_click(msg)` on the row |
| settings_view.blood close button | "×" | `.X` |
| settings_view.blood categories | text | `.Palette` `.Cpu` `.ImageSettings` `.MonitorCog` `.FileText` `.CircleQuestionMark` |
| batch_view.blood prev / next | "‹" "›" | `.ChevronLeft` `.ChevronRight` |

## Electron renderer usage (paths under renderer/components)

| Icon | Used in |
|---|---|
| AlertFilled | public/alert-icon.svg |
| ArrowDownWideNarrow | history/index.tsx |
| ArrowRight | onboarding/steps/ready/ready-step.tsx |
| ArrowUpNarrowWide | history/index.tsx |
| ArrowUpRight | sidenav.tsx |
| Bell | nav-user.tsx |
| Brain | sidebar/upscayl-tab/select-model-dialog.tsx |
| Camera | app-sidebar.tsx |
| ChartBar | app-sidebar.tsx |
| Check | onboarding/steps/features/batch-visual.tsx, onboarding/steps/features/models-visual.tsx, onboarding/steps/ready/ready-step.tsx, sidebar/settings-tab/select-theme.tsx, ui/checkbox.tsx, ui/dropdown-menu.tsx, ui/select.tsx |
| ChevronDown | sidebar/upscayl-tab/select-model-dialog.tsx, ui/select.tsx |
| ChevronLeft | main-content/slider-handle.tsx, sidebar/upscayl-tab/model-image-comparison.tsx, ui/pagination.tsx |
| ChevronRight | main-content/slider-handle.tsx, remove-background/index.tsx, sidebar/sidebar-button.tsx, sidebar/upscayl-tab/model-image-comparison.tsx, steps/step-parts.tsx, ui/breadcrumb.tsx, ui/dropdown-menu.tsx, ui/pagination.tsx |
| ChevronUp | main-content/toolbar.tsx, sidenav.tsx, ui/select.tsx |
| ChevronsLeftRight | onboarding/steps/welcome/compare-preview.tsx |
| CircleCheck | remove-background/index.tsx, ui/sonner.tsx |
| CircleExclamationPoint | remove-background/index.tsx |
| CirclePlus | nav-main.tsx |
| CircleQuestionMark | app-sidebar.tsx, command-palette.tsx, remove-background/index.tsx, sidebar/settings-tab/settings-sidebar.tsx |
| CircleUserRound | nav-user.tsx |
| CircuitBoard | sidebar/settings-tab/system-info.tsx |
| Cloud | history/index.tsx, sidebar/upscayl-tab/upscayl-steps.tsx |
| Columns2 | main-content/toolbar.tsx, remove-background/index.tsx |
| Command | defined only, no importer found |
| Copy | sidebar/settings-tab/log-area.tsx |
| CopyCheck | sidebar/settings-tab/log-area.tsx |
| CornerDownLeft | command-palette.tsx |
| Cpu | command-palette.tsx, sidebar/settings-tab/settings-sidebar.tsx, sidebar/settings-tab/system-info.tsx |
| CreditCard | nav-user.tsx |
| Database | app-sidebar.tsx |
| Dot | sidebar/upscayl-tab/upscayl-steps.tsx |
| DownArrowFilled | public/down-arrow.svg |
| Download | history/history-card.tsx, remove-background/index.tsx |
| DropCursor | remove-background/index.tsx |
| Ellipsis | main-content/more-options-drawer.tsx, ui/breadcrumb.tsx, ui/pagination.tsx |
| EllipsisVertical | nav-user.tsx |
| Eraser | history/index.tsx, main-content/toolbar.tsx, onboarding/steps/features/features-step.tsx, remove-background/index.tsx, sidenav.tsx |
| Eye | remove-background/index.tsx |
| EyeClosed | remove-background/index.tsx (EyeToggle, closed state) |
| Feather | remove-background/index.tsx |
| File | app-sidebar.tsx |
| FileChartColumn | app-sidebar.tsx |
| FileImage | command-palette.tsx, onboarding/steps/ready/ready-step.tsx, sidebar/upscayl-tab/upscayl-steps.tsx |
| FileText | app-sidebar.tsx, sidebar/settings-tab/settings-sidebar.tsx |
| Folder | app-sidebar.tsx, history/history-card.tsx, sidebar/upscayl-tab/model-details-panel.tsx |
| FolderOpen | command-palette.tsx, main-content/index.tsx, onboarding/steps/features/batch-visual.tsx, remove-background/index.tsx |
| FolderSearch | history/history-card.tsx |
| Folders | history/index.tsx, sidebar/upscayl-tab/upscayl-steps.tsx, steps/step-parts.tsx |
| GallerySend | steps/step-parts.tsx |
| Gamepad2 | sidebar/settings-tab/system-info.tsx |
| GitBranch | sidebar/settings-tab/system-info.tsx |
| Heart | onboarding/steps/welcome/welcome-step.tsx |
| History | history/history-card.tsx, sidenav.tsx |
| Home | command-palette.tsx, sidenav.tsx |
| Image | command-palette.tsx |
| ImageOff | command-palette.tsx, history/history-card.tsx |
| ImagePlus | history/history-viewer.tsx |
| ImageSettings | sidebar/settings-tab/settings-sidebar.tsx |
| Info | main-content/info-drawer.tsx, sidebar/settings-tab/system-info.tsx, ui/sonner.tsx |
| Layers | command-palette.tsx, onboarding/steps/features/features-step.tsx, remove-background/index.tsx, sidebar/settings-tab/system-info.tsx, sidebar/upscayl-tab/upscayl-steps.tsx |
| LayoutDashboard | app-sidebar.tsx, sidenav.tsx |
| LayoutGrid | history/index.tsx |
| Lens | main-content/toolbar.tsx |
| List | app-sidebar.tsx |
| LoaderCircle | history/history-card.tsx, history/history-viewer.tsx, remove-background/index.tsx, ui/sonner.tsx |
| Lock | onboarding/steps/preferences/preferences-step.tsx |
| LockKeyhole | sidebar/upscayl-tab/upscayl-steps.tsx |
| LogIn | sidenav.tsx |
| LogOut | nav-user.tsx, sidenav.tsx |
| Mail | nav-main.tsx |
| Maximize | main-content/toolbar.tsx, sidebar/upscayl-tab/model-details-panel.tsx |
| Minimize | main-content/toolbar.tsx |
| Minus | main-content/zoom-slider.tsx |
| ModalClose | news-modal.tsx, upscayl-cloud-modal.tsx |
| Monitor | onboarding/steps/welcome/welcome-step.tsx, sidebar/upscayl-tab/upscayl-steps.tsx |
| MonitorCog | command-palette.tsx, sidebar/settings-tab/settings-sidebar.tsx |
| MonitorSmartphone | sidebar/settings-tab/system-info.tsx |
| Moon | onboarding/steps/preferences/appearance-toggle.tsx |
| OctagonX | ui/sonner.tsx |
| Palette | command-palette.tsx, remove-background/index.tsx, sidebar/settings-tab/settings-sidebar.tsx |
| PanelLeft | main-content/index.tsx, ui/sidebar.tsx |
| Pipette | ui/color-picker.tsx |
| Plus | main-content/zoom-slider.tsx, remove-background/index.tsx |
| RefreshCw | history/index.tsx, remove-background/index.tsx |
| RotateCcw | main-content/toolbar.tsx, remove-background/index.tsx |
| Save | remove-background/index.tsx |
| Scaling | sidebar/settings-tab/select-image-scale.tsx |
| ScrollText | command-palette.tsx |
| Search | app-sidebar.tsx, command-palette.tsx, sidebar/upscayl-tab/select-model-dialog.tsx |
| SearchPlus | history/index.tsx, main-content/zoom-slider.tsx |
| Settings | command-palette.tsx, sidenav.tsx |
| Settings2 | app-sidebar.tsx, remove-background/index.tsx |
| ShieldCheck | defined only, no importer found |
| SidebarClosed | defined only, no importer found |
| SidebarOpened | defined only, no importer found |
| Skull | error-page.tsx |
| SolarGallery | main-content/instructions-card.tsx |
| SolarLibrary | main-content/instructions-card.tsx |
| Sparkles | onboarding/steps/welcome/compare-preview.tsx, onboarding/steps/welcome/welcome-step.tsx, remove-background/index.tsx, sidebar/upscayl-tab/upscayl-steps.tsx |
| Square | remove-background/index.tsx, sidebar/upscayl-tab/upscayl-steps.tsx |
| SquareArrowOutUpRight | history/history-card.tsx |
| Star | sidenav.tsx |
| Sun | onboarding/steps/preferences/appearance-toggle.tsx |
| Trash | history/history-card.tsx |
| Trash2 | history/index.tsx |
| TriangleExclamationPoint | sidebar/upscayl-tab/upscayl-steps.tsx, ui/sonner.tsx |
| Upload | sidebar/upscayl-tab/upscayl-steps.tsx |
| User | sidenav.tsx |
| Users | app-sidebar.tsx |
| WandSparkles | onboarding/steps/features/features-step.tsx, onboarding/steps/ready/ready-step.tsx |
| X | history/history-viewer.tsx, sidebar/settings-tab/select-image-scale.tsx, ui/dialog.tsx, ui/sheet.tsx |
| Zap | sidenav.tsx |

Logo: `sidebar/upscayl-logo.tsx`, `remove-background/index.tsx` (drawn approximation of icon.png: no glass shading or drop shadow).

## Regenerate / check

```
python3 -I blood/app/icons/gen.py <repo> <node_modules/lucide-react 1.89.0>
. blood/env.sh && cd blood && blood build app/icons/gallery.blood -o build/icons-gallery
./build/icons-gallery app/icons/gallery.png
```
`data.blood` is generated. Lucide paths are ISC licensed (`LICENSE.lucide`).
The hover animations of the Electron icons are not reproduced.
