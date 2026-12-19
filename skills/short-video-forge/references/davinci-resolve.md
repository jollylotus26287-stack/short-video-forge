# DaVinci Resolve scripting notes

Use Resolve when the user wants an editable project, LUT-based grading, or Fusion title templates. For fast batches
of teasers, the Python compositor is quicker and fully reproducible.

Notes from Resolve Studio 21.0.x on macOS with the official `DaVinciResolveScript` module (no third-party bridge).

## Setup

- **Free vs Studio**: external scripting (a Python process talking to a running Resolve) needs Studio, or the free
  version with an in-app bridge. Don't guess the edition from the app name — the Studio app bundle is also called
  "DaVinci Resolve". Check the log (`…/Blackmagic Design/DaVinci Resolve/logs/davinci_resolve.log` says
  "Running DaVinci Resolve Studio") or the license file.
- Preferences → System → General → *External scripting using* = Local.
- Environment for your Python process (macOS paths):
  ```bash
  export RESOLVE_SCRIPT_API="/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting"
  export RESOLVE_SCRIPT_LIB="/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so"
  export PYTHONPATH="$PYTHONPATH:$RESOLVE_SCRIPT_API/Modules/"
  ```
  then `import DaVinciResolveScript as dvr; resolve = dvr.scriptapp("Resolve")`.
- Resolve 21.1+ ships its own MCP server and adds transitions / fades / speed to the API. Back up the project library
  before upgrading.

## What works (21.0.x)

- Import media, create timelines, place clips with in/out points: `MediaPool.AppendToTimeline([{mediaPoolItem,
  startFrame, endFrame, trackIndex, recordFrame}])`. **`endFrame` is exclusive**: N frames → `startFrame + N`.
- Static zoom/pan via clip properties; animated moves via a Fusion Transform with keyframes.
- Project setting `timelineInputResMismatchBehavior = scaleToCrop`: a 4K landscape clip on a 1080×1920 timeline is
  center-cropped to fill.
- Grading with LUTs: `item.GetNodeGraph().SetLUT(1, "Sony/SLog3SGamut3.CineToLC-709TypeA.cube")` (Sony S-Log3 example).
- Render queue to H.264; poll `GetRenderJobStatus` and use `CompletionPercentage`.

## Traps

- **Localized strings**: with a non-English UI, item types ("Timeline", "Still") and render status ("Complete") come
  back localized. Don't compare against English strings; check percentages / properties instead.
- **Titles**: `Timeline.InsertFusionTitleIntoTimeline("Text+")` inserts at the playhead on V1 and pushes later clips
  right. To overlay title cards: build each card in its own timeline, then `AppendToTimeline` that timeline onto V2
  (`trackIndex=2`, absolute `recordFrame`). The background stays transparent.
- Text+ node is called `Template`; set `StyledText`, `Font`, `Style`. Japanese works with Hiragino Sans W6/W8; `\n`
  breaks lines. Template packs (`.drfx`) can be inserted by title name.
- A template that references a font you don't have fails at render time with "unable to process Fusion composition".
  Edit `Font` / `Style` to an installed font.
- Text size: template sizes are often small for 1080-wide vertical; ~0.11 for captions, ~0.13 for hook cards.
- Stills ignore `endFrame` and land with the default still duration (5 s) unless you change the preference.
- Not available before 21.1: transitions, fades, speed changes; audio volume changes are ignored.
- On the free edition avoid AI features (subtitles, transcription, voice): an upgrade dialog blocks all later API calls.
- `ExportCurrentFrameAsStill` is unreliable on repeated calls; verify renders by extracting frames from the MP4 with
  ffmpeg instead.
- Timeline interchange: FCP7 XML (xmeml) imports more reliably than FCPXML (FCPXML 1.10 has been reported to drop audio).
- Third-party Resolve MCP servers exist; review them before use — a token gives full control of Resolve, and some
  tools run arbitrary scripts/hooks.
