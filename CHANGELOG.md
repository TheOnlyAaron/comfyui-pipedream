# Changelog

## 0.3.3 (unreleased)

### PD Load
- **load all** button and canvas menu entry (*Pipedream: load all PD Loads*):
  runs every PD Load in the workflow in one queue, e.g. after opening it
- **hide options** / **show options**: a compact view with just the outputs,
  the buttons and the preview; values are kept and the choice is saved
- Dropping a file in `absolute` mode keeps the node absolute: the desktop
  app's file path is used when it gives one, otherwise the uploaded copy's
  full path

### PD Sound
- Runs of selected nodes (PD Load's **load**, **load all**, the toolbar's
  run selected) no longer play the queue-finished sound, unless the PD Sound
  is one of the nodes run

### Docs
- Example values and screenshots use `ComfyUI` as the client and facility
  name

## 0.3.2 (2026-11-30)

### Fix
- The node help pages are back in the registry package. 0.3.1 left out
  `web/docs/` by mistake: comfy-cli reads `.comfyignore` with gitignore
  rules, where `docs/` matches a `docs` folder at any depth. Every entry is
  now anchored to the repository root (`/docs/`), and a test checks it

## 0.3.1 (2026-11-30)

### Comfy Registry scan
- The topic pages in `docs/` (tokens, wedges, EXR metadata, profiler,
  pipeline integration, ...) are left out of the registry package. The
  registry's scanner flagged 0.3.0 for the example code in
  `docs/pipeline.md` (examples for pipeline tools that run
  outside ComfyUI). The pages stay on GitHub, where the README and the node
  help pages link to them; the node help pages in `web/docs/` still ship

## 0.3.0 (2026-11-30)

### License
- From 0.3.0, PipeDream is licensed under the Apache License 2.0 with the
  Commons Clause condition (was MIT): free to use, including for commercial
  work made with it, and to modify and share with the LICENSE and NOTICE
  files kept; not to be sold, or offered as a paid product or service whose
  value comes mainly from it. Versions up to 0.2.3 remain MIT

### Branding
- PipeDream icon and banner for the Comfy Registry and ComfyUI-Manager
  (`Icon` / `Banner` in `pyproject.toml`), a logo at the top of the README
  (light and dark), and a GitHub social preview image, all in
  `docs/images/brand/` (left out of the registry package)

### Comfy Registry scan
- PD Sound's built-in sounds are WAV files in `web/sounds/`, played with
  an `<audio>` element, instead of being synthesized with Web Audio when
  they play. They sound the same: they were rendered from the same synths
  (`tools/sound_synths.js`, re-render with `node tools/render_sounds.mjs`)
- The `$OCIO environment` config choice asks OpenColorIO for `$OCIO`
  rather than reading the environment itself
- `tools/` (the docs generator and the sound renderer) is left out of the
  registry package
- **Breaking:** the facility settings file is named by a pointer file,
  `pipedream_facility.txt` in ComfyUI's user folder (survives pack updates),
  else in the pack folder, holding the facility TOML's path. The
  `PIPEDREAM_COMFYUI_CONFIG` environment variable is no longer read: deploy
  a pointer file before updating (see docs/settings.md, "Moving from the
  environment variable"). The settings summary, token panel and sidecar
  `sources` name the pointer file used
- Pipedream reads no environment variables and starts no programs
- PD Sound's `custom URL` only plays files from the ComfyUI server itself: a
  path under the pack's web folder, or a ComfyUI route such as
  `/api/view?type=input&filename=done.wav` for a file in the input folder.
  A link to another site plays the chime instead, so a shared workflow
  can't make the browser fetch from elsewhere
- [Pipeline integration](docs/pipeline.md): connecting ftrack, Flow,
  Deadline or a publish tool through settings, sidecars, EXR metadata and
  ComfyUI's own API, without a script-running node

### PD Save
- **preview wedge** is now **preview outputs**: it lists the path(s) a run
  would write, with or without a wedge

### PD Profiler accuracy
- Real sizes from runs: each node's output shapes are recorded as it runs
  and reused, while its inputs and everything upstream are unchanged,
  wherever a size would otherwise be worked out from widgets or be unknown
  (an EXR or sequence in PD Load, a model upscale, a custom resizer). Kept
  for the last 16 prompts, and saved with the node times on the profiler
- VAE Encode is a stage: the VAE's weights plus ComfyUI's encode estimate
  per family. A latent made by VAE Encode gets its size from the image
  chain, which the profiler now reads through PD Load (the file's header),
  ComfyUI's Resize Image/Mask (every resize mode) and other V3 nodes
  (MatchType outputs, DynamicCombo widgets). Before, such a latent was
  "unknown" and the sampler and decode stages showed weights only
- An encode or decode that doesn't fit whole counts one of ComfyUI's
  fallback tiles (512 px, or 256 px for video VAEs) toward the peak, and the
  report gives the untiled figure
- RAM includes every image output upstream whose size is known (a large
  loaded image and its resized copy both stay in RAM), even with no stage to
  chart; the chart gives small parts (latents, pixels next to gigabytes of
  weights) a visible sliver
- The node no longer runs on every queue: like any ComfyUI node it re-runs
  when its widgets or anything upstream change. A PD Save fed by its
  `exr_metadata` no longer writes (or reports "nothing written") on every
  queue of an unchanged graph
- Verdicts follow ComfyUI's `load_models_gpu`: weights get the budget left
  after the batch-1 sampling estimate and the OS margin. A stage that only
  fits with cond and uncond run one at a time says so; cfg 1 uses the
  batch-1 estimate. "over budget" now means the working memory alone
  doesn't fit; a stage whose weights don't fit "offloads" (or "streams"
  under Dynamic VRAM) part of them instead
- The OS margin matches ComfyUI's (400 MB on Linux, 600 MB on Windows, or
  `--reserve-vram`)
- VAE decode falls back to tiled only when the decode memory itself
  doesn't fit; VAE weights are offloaded first (except LTX 2.4's)
- Models: MiniMax H3 (diffusion, VAE and frame mapping), Flux 2 VAE dtypes,
  diffusers-layout UNets, LTX-2 audio VAE and vocoder in checkpoints,
  plain fp8 files upcast on GPUs without fp8 compute, VAEs cast as a whole
- File-name fallbacks use ComfyUI's memory factors (Wan 14B 2.30, HunyuanVideo
  1.5 4.0, LTX 5.5, ...)
- Cached nodes are reported as cached (ComfyUI sends no progress events for
  them, so they showed as "not measured"). Only prompts with an enabled PD
  Profiler are watched
- `Wan22ImageToVideoLatent` applies `batch_size` only with a `start_image`,
  as ComfyUI does
- Measured runs also record device memory in use and Dynamic VRAM usage,
  which include memory PyTorch's allocator doesn't count; the chart uses
  the larger peak
- [Profiler accuracy](docs/profiler-accuracy.md): how each number was
  checked against ComfyUI's code, 73 real model headers, published
  requirements and measured runs, with sources

### Example workflows
- Every workflow writes into `output/pipedream_demo/<workflow folder>/`
  (07 and 08 used `wedges/05_prompt/` and `wedges/06_products/`), and
  overwrites its own files when run again
- Stale per-node `widgets_values_named` copies (out of date in places) are
  removed from the workflow files; ComfyUI never read them

### Tools
- `tools/smoke_workflows.mjs` loads every example workflow in Nodes 2.0
  and the classic frontend and queues the ones whose models are present

### PD Output is now PD Save
- Renamed to pair with PD Load, as ComfyUI's Load Image / Save Image do.
  The node class is now `PDSave`; sidecars record `"node": "PDSave"`
- `PDOutput` stays as a hidden alias (deprecated, out of search), so saved
  workflows, API prompts and scripts that use it still load and run; older
  sidecars are still recognised. The alias will go in a later minor release
- The `[output]` settings table keeps its name
- Example workflows use PD Save

### Documentation
- Demo clips (GIFs) on the PD Load, PD Wedge, PD Sound (with an mp4 that
  has the sound), EXR metadata and OCIO node pages
- The docs moved to one page per node, shown in ComfyUI's node help panel
  (`web/docs/<Class>.md`, with the inputs and outputs table generated by
  `tools/node_docs.py`), plus topic pages in `docs/` (tokens, wedges, EXR
  metadata, alpha, settings, install) and a slim README that links to them

## 0.2.3 (2026-11-25)

### Copy Path replaces Explore
- PD Output's **Explore Output** and PD Load's **Explore Input** become
  **Copy Path**: the file's full path goes to the clipboard, to paste into
  Explorer, Finder, Nuke or any other application. It works from any
  browser, including one on another machine over plain http (Explore only
  worked on the ComfyUI machine)
- Pipedream no longer starts other programs: the file manager code and
  its `subprocess` calls are gone (the Comfy Registry's security scan
  flagged them)
- PD Load's `/pipedream/load/explore` route is now `/pipedream/load/path`
  (returns the path); PD Output's `/pipedream/output/reveal` is removed

### Releases
- Minor versions (0.3.0, ...) get a GitHub release with their changelog
  notes, after the registry publish succeeds

## 0.2.2 (2026-11-25)

### EXR metadata (new)
- EXR header metadata flows through the graph as an `EXR_METADATA` stream,
  per frame, with EXR types kept (unknown types carried as raw bytes)
- **PD Load:** `exr_metadata` output with each loaded EXR frame's
  attributes (structural ones left out)
- **PD Output:** `exr metadata` inputs (exr only, auto-growing up to 8,
  merged in order, frame N into frame N). Nothing is written unless one
  is connected; writing without a connection strips a loaded file's
  metadata. The sidecar lists the names written
- **PD Project Context, PD Custom Context:** `exr_metadata` output, each
  token as `pipedream/<token>` (setting `exr.metadata_prefix`)
- **PD Profiler:** `exr_metadata` output under `pipedream/profiler/`
  (budget, peak, stages, latent, model paths, measured time and VRAM)
- **PD EXR Metadata Get** (new node): lists the stream, marks values that
  vary by frame, outputs one value by key; **preview** button
- **PD EXR Metadata Merge** (new node): combines up to 8 streams frame by
  frame (later inputs win), without needing a PD Output
- Written by rewriting FFmpeg's EXR header in place (attributes inserted,
  offset table shifted); standard library only

### PD Profiler (new)
- Connect it to anything: it profiles only what that input reads from
  (models, latent shapes, VRAM per stage, RAM, time), so several flows in
  one graph each get their own numbers. No outputs; put it after PD Output
  or branch it off a flow
- **profile** evaluates without queuing anything; queued runs add measured
  node times, the run's VRAM peak (optionally per node), the models
  ComfyUI holds and the input received
- Models are read from their file headers (safetensors, GGUF) and
  identified with ComfyUI's own detection; memory uses ComfyUI's own
  formulas (`memory_required`, VAE `memory_used_decode`, tiled per tile)
- Flags sizes ComfyUI rounds down (1080 → 1072 on 16-px models) and frame
  counts off the 4k+1 / 8k+1 grid
- `vram_gb` / `ram_gb` emulate another machine; **use this machine**
  restores this one's values
- Wedges: follows only the selected row; time estimates spell out once
  per queue + jobs × per job
- API nodes count as zero and are flagged
- Memory chart on the node: a horizontal bar per stage, split into models /
  working / latents, against the VRAM budget line, labelled with how much
  is free or how far over (overflow hatched); peak stage marked, measured
  times and peak after a run; a RAM bar of models and pixels
- `export_sidecar` writes `<name>.profile.json` next to PD Output's file
  (link its `path`), into a folder, or into `output/pipedream_profiles`
- [docs/profiler.md](docs/profiler.md): where each number comes from, the
  sidecar format, use without the browser
- New settings: `profiler.enabled`, `profiler.vram_gb`, `profiler.ram_gb`,
  `profiler.vram_per_node`, `profiler.export_sidecar`

### PD Profiler
- The chart no longer stretches when the node is resized (Nodes 2.0)
- An over-budget stage says ComfyUI runs it with weights offloaded rather
  than that it may run out of memory

### Example workflows
- 02 Load and save merges the project context and a custom context into
  the EXR headers and reads them back with PD EXR Metadata Get
- 06 Wedge basics adds PD Profiler with a sidecar per job

## 0.2.1 (2026-11-24)

### Example workflows
- Reorganised so each topic has its own workflow and every node appears in
  at least one: 01 Tokens, 02 Load and save, 03 Video frames, 04 Sound
  (new), 05 Colour with OCIO, 06 Wedge basics (new, no model needed),
  07 Prompt wedge, 08 Product matrix. The old 01–06 folders are replaced

### PD Tokens To String
- **preview** button runs just the node (and its context) and shows the
  resolved text on the node; the panel also updates on every run. It is now
  an output node, so it runs even with nothing connected to its output

### PD Load
- `sequence_mode` (**auto** / **single file** / **sequence**) replaces the
  `sequence_from_file` switch. Saved workflows and API prompts convert
  (on → auto, off → single file); the example workflows are updated
- **auto** decides whether a single numbered file loads its sequence from
  PD Output's sidecar first (a single image's own sidecar has no
  `sequence`; a sequence's sidecar names its pattern), then frame sizes,
  then unpadded numbers of different lengths (wedge outputs such as
  `seed_1` … `seed_10`); otherwise it guesses a sequence
- The info panel says what was decided, why, and which `sequence_mode`
  overrides it; the frame-size error suggests **single file**

## 0.2.0 (2026-11-24)

### Comfy Registry
- Published to the Comfy Registry as `PipeDream` (publisher `theonlyaaron`),
  so it installs from ComfyUI Manager. A GitHub Action publishes whenever
  the version in `pyproject.toml` changes on `main`
- README: install from Manager, comfy-cli or git clone; registry link
- `pyproject.toml` is the single source of the version (`__version__`
  reads it); registry license format; `.comfyignore` leaves tests out

### PD Output and PD Load fixes
- PD Output: **Explore Output** button shows the last written file in
  Explorer/Finder; the path is saved with the workflow
- PD Output: the sidecar stores the workflow, and dropping a sidecar on
  ComfyUI reopens it (older sidecars open from their API prompt) instead of
  failing with "e is not iterable"
- PD Output: the `template` widget reads `file`, like PD Load (the input
  name is unchanged, so saved workflows and API prompts keep working). An
  empty file name now stops with an error instead of writing nothing
- PD Load: **Explore Input** button opens the folder of the file
- PD Load: drop zone for files dragged from Explorer (copied to
  `input/pipedream` and loaded from there; sequences and sidecars too)
- PD Load: the `sequence_from_file` size check reads EXR and DPX headers,
  so wedge outputs such as `Sr388_256.exr` and `Sr388_512.exr` stay single
  images
- PD Sound: the error tone is a buzzer; the test error tone button is gone
- PD Load: `sequence_from_file` leaves numbered files of different sizes
  (photos) as single images instead of failing on the size check

### Workflows, docs and cleanup
- Example workflows 01 (output basics), 02 (load and read back), 03 (video
  utilities) and 04 (colour with OCIO) run without a model, using ComfyUI's
  `input/example.png`; 05 and 06 (wedges) are unchanged
- README tightened; node names stay on one line in the table
- PD Load: a full path in `file` (e.g. PD Output's `path`) is used as is,
  whatever `path_mode` and `base_path` say. `sequence_from_file` is an
  optional input, so API prompts without it keep working
- PD Output previews ProRes and other video it cannot show directly as a
  playable mp4 (was an animated WebP), the same as PD Load
- Shared code: `core/paths.py` (frame mark, root folder and inside-folder
  checks for PD Output and PD Load), `core/comfy.py` (ComfyUI folders and
  server routes), preview helpers in `core/media.py`, and
  `trackPreviewMedia` in `web/pd_common.js`

### PD Load and PD OCIO Apply LUT
- PD Load: `template` is now `file` (settings `load.template` →
  `load.file`, empty by default). Paste a full file path into `file` or
  `base_path` (quotes from Windows' "Copy as path" are fine) and it is
  split into the two fields and loaded. A **load** button runs just this
  node (PD Load is now an output node). `fps_from_file` uses a video's
  frame rate, with `fps` as the override. Sequences and video preview as a
  playable clip. `sequence_from_file` (on by default): a file that is one
  frame of a sequence loads the whole sequence; off, just that frame
- New **PD Load**, the inverse of PD Output: a token template (with context
  and wedge tokens) resolved under ComfyUI's input folder or an
  absolute/UNC base path loads a single image, an image sequence
  (`{frame}`, `####`, `%04d`, or PD Output's `name.1001.png`) or a video.
  Outputs images, mask, fps, frame_count, first_frame, path, context (PD
  Output's sidecar tokens), video and audio. Frame range, every-nth, 16-bit
  and float precision, EXR un-premultiply and `linear to sRGB`. Files are
  re-read when they change on disk. New `[load]` settings
- New **PD OCIO Apply LUT**: applies a LUT file (.cube, .3dl, .spi3d,
  CLF/CTF, CDL...) forward or inverse, from a local or network path

### Renames and fixes
- Renamed nodes (class names too, so workflows saved with the old names
  need the nodes re-added): PD Shot Token → **PD Tokens To String**
  (`PDTokensToString`), PD Video Frame → **PD Video Get Frame**
  (`PDVideoGetFrame`), PD Image Frame → **PD Image From Batch**
  (`PDImageFromBatch`). The `[shot_token]` settings table is now
  `[tokens_to_string]`
- PD Project Context: `artist` is now `user`, and the token is `{user}`
- PD Output token panel: no resize handle of its own; it fills the node, so
  resizing the node resizes it (both renderers). Smaller on a new node
- Wedge preview: the panel could miss the result when the preview finished
  before the queue request returned

### Wedges (rework, #3)
- PD Wedge is rebuilt around rows: each row is an input of any type (image,
  prompt, model, video...) paired with a text value, the token's value for
  PD Output. Rows grow as they are used (up to 16); empty rows are skipped.
  An unlinked row's value is its text. Outputs: `value`, `text`, `int`,
  `float` and `wedge` (a chain for further wedges and PD Output). Inputs are
  lazy, so only the selected row's branch is computed. Optional `group`:
  wedges sharing a group step together instead of multiplying. Old PD Wedge
  workflows do not load into the new node
- One Queue click queues one job per combination of wedge rows. The prompt
  is built once, so every job has the same seed. The first wedge in a chain
  varies fastest; wedges in the same group step together and need the same
  number of rows. Above 20 jobs a confirmation shows the count. Only wedges
  that feed an output count. Wedge errors (no rows, mismatched group) mark
  the wedge like a validation error. The jobs come from
  `POST /pipedream/wedge/plan`
- PD Output has an optional `wedge` input (the last wedge of a chain). It
  adds `{<token>}` and `{<token>_idx}` for each wedge, plus `{wedge_idx}`
  and `{wedge_total}`, over the context tokens; the sidecar records the job
  and each wedge's row under `wedge`
- PD Wedge `solo`: run only that row number (0: every row), for a test
  render. In a group it pins the whole group
- PD Output "preview wedge" button: lists the path of every job in the
  token panel without running the graph or writing anything. Only what
  feeds the file name runs (context, wedges); wedges compute none of their
  row inputs. Shows the job count and warns about wedges not chained into
  the node, paths written by more than one job, and existing files when
  overwrite is off
- Example workflows 05 (prompt wedge) and 06 (product matrix: grouped and
  chained wedges) replace the old wedge READMEs. `docs/wedges-headless.md`
  notes how to expand wedges for prompts posted without the browser
- PD Rasterizer is removed; PD Output's wedge preview replaces it

### Alpha masks and premultiplication
- PD Video To Images and PD Video Frame have a new `mask` output (after
  `images`/`image`) with the video's alpha, 1.0 = opaque. Alpha planes
  (ProRes 4444, other `yuva*`, `rgba`, `gbrap*`) are decoded at full
  precision in the same pass and with the same frame selection as the
  images. Videos without alpha give a full-opacity mask of the same size and
  count. In-memory videos use their own alpha or RGBA channel 4. This shifts
  the later outputs by one, so links to `audio`/`fps`/`frame_count` (and
  `frame_index`/`frame_count`/`fps`) in workflows saved during 0.2.0
  development need reconnecting
- PD Image Frame: new optional `mask` input and `mask` output that picks the
  same frame (a single-frame mask is used for every frame); without a mask it
  outputs RGBA channel 4, else full opacity. Later outputs shift by one
- PD Output writes EXR alpha premultiplied, as the OpenEXR spec defines
  (RGB x alpha, after the sRGB to linear decode). PNG, WebP and ProRes 4444
  stay straight. The sidecar records `alpha.premultiplied`
- README section "Alpha and premultiplication": conventions per format,
  how to interpret ProRes 4444 (straight), and the inverted MASK of core
  Load Image / Join Image with Alpha (use Invert Mask)
- PD Video Frame and PD Image Frame show `index` only when mode is `index`
  (web/pd_video.js)
- PD Project Context "reset version" on an empty or non-numeric version
  resets to the configured `project.version` default (v001 when none is set)

### Facility / user defaults
- New TOML settings: built-in defaults, then `pipedream.toml` in the pack
  folder (user, git-ignored), then the file in `PIPEDREAM_COMFYUI_CONFIG` (facility).
  Keys override only when present and valid; invalid values, unknown keys,
  bad TOML and a missing facility file warn once in the console. Read with
  `tomllib` (or `tomli`), no new dependency. Restart ComfyUI after edits
- Tables `[output]`, `[exr]`, `[sequence]`, `[tokens]` (+ `[tokens.extra]`),
  `[shot_token]`, `[project]`, `[ocio]`, `[sound]`, defined once in the
  `core/settings.py` schema, which also generates `pipedream.example.toml`
- Node widget defaults come from the settings (saved workflows keep their
  values). Token delimiters, date/time formats, extra tokens and the
  sequence frame separator apply when resolving tokens
- The PD Output token reference ends with the loaded settings files, and
  the sidecar records them under `settings.sources`
- Added `tests/` (standard library unittest) for the settings and tokens

### PD Output: alpha, sequences, sRGB to linear
- Image sequences (breaking): image formats write one file per frame,
  numbered from the new `start_frame` (default 1001) at `{frame}` in the
  template, or as `name.1001.ext` without it (previously `name_0000.ext`).
  Single images get no number unless `{frame}` is used. Video formats drop
  `{frame}`. The sidecar is named without the frame number and records the
  frame range and `####` pattern. The token reference shows the range.
- Overwrite off now skips the whole sequence when any frame exists,
  instead of writing a mix of old and new frames
- New optional `alpha` input (IMAGE luminance, MASK, or VIDEO frames; one
  frame or one per frame, same size, otherwise a clear error). Written to
  png/webp (RGBA), exr (RGBA, alpha unconverted) and mov as ProRes 4444
  (`yuva444p10le`). The 4th channel of RGBA images is used when `alpha` is
  not connected. jpg/mp4/webm/ProRes 422 HQ drop it with a console warning
- New `prores_profile` (auto / 422 HQ / 4444). auto picks 4444 when there
  is an alpha
- New `exr_colorspace` (as is / sRGB to linear), using the piecewise sRGB
  EOTF extended above 1.0. Recorded in the sidecar
- The frontend hides the `alpha` input for formats without alpha and the
  `video` output for image formats (never while linked). Also hides
  `start_frame`/`frame_padding` for video, `prores_profile` unless mov and
  `exr_colorspace` unless exr. Slot hiding uses the new `showSlots()` in
  web/pd_common.js
- Widgets reordered/inserted (`format`, `start_frame`, `frame_padding`,
  `prores_profile` after `crf`, `exr_colorspace` after `exr_compression`).
  ComfyUI restores widget values by position, so PD Output nodes in
  workflows saved before this change may load with shifted values. Re-create
  those nodes

### Breaking cleanup
- Removed the legacy PD Output Relative / PD Output Absolute nodes and the
  PDOutputNamer / PDNetworkOutput aliases; use PD Output
- PD Shot Token now resolves its template against an optional context input
  instead of its own project/shot/version/date/time widgets
- PD Project Context is no longer an output node and has no hidden inputs
- Removed core/compat.py, core/utils.py (merged into core/media.py),
  core/display.py (now core/common.py, which also holds the shared
  wildcard type), requirements.txt, the original design brief and the
  placeholder workflow READMEs other than the wedge examples (05, 06)
- Frontend helpers shared through web/pd_common.js; all extensions use
  `isInputConnected` and target current (Nodes 2.0) frontends only

### Changes

- PD Project Context: added optional context input for override chaining
- PD Project Context: added auto_increment_version (persistent, like seed)
- New node: PD Custom Context (user-defined key/value token pairs)
- PD Custom Context: pairs auto-expand as names are filled, up to 10 (#7);
  all pairs are optional inputs and workflows saved with the old 5 fixed pairs
  load with their values intact
- PD Project Context: version auto-increment now happens in the frontend at
  queue time, so batch count > 1 gives each run its own version (#5)
- PD Project Context: version prefixes may now contain any characters before
  the trailing number (e.g. `take_0042`)
- PD Project Context: added "reset version" and "reset all versions in graph"
  buttons, plus a canvas menu entry for the global reset (#4)
- Moved the PD Project Context extension into web/pd_version.js
- Replaced PD Output Namer + PD Network Output with:
  - PD Output Relative (saves to ComfyUI output dir)
  - PD Output Absolute (saves to absolute/UNC path)
- Both output nodes show a token reference panel after execution
- PD Switch: simplified to single-channel with auto-growing inputs (2–8)
- Added 💭 emoji prefix to all node display names (with Windows fallback)
- Frontend extensions: shared code in web/pipedream.js, per-feature files in web/pd_*.js
- Nodes 2.0 fixes (#21): token reference and Rasterizer panels render in both
  renderers, PD Switch starts with 2 inputs and resizes as inputs change
- Removed the unused V3 wrapper (`wrap_as_v3`); nodes register via `NODE_CLASS_MAPPINGS` only (#17)
- New video nodes (Pipedream/Video, core `VIDEO` type, PyAV decode helpers in core/video.py):
  - PD Images To Video (in-memory video from images + optional audio)
  - PD Video To Images (range / every-Nth decode with matching audio)
  - PD Video Frame (first / last / index with keyframe seeking)
  - PD Image Frame (first / last / index for image batches)
- New node: PD Sound (#10) (browser sound cue with wildcard passthrough; plays when the node is reached or when the queue finishes; six synthesized sounds plus custom URL; optional error tone and play-when-cached; JS in web/pd_sound.js)
- New node: PD Output, combining Output Relative and Output Absolute with a
  `path_mode` switch (relative/absolute) and video formats (#11)
  - mp4 (H.264), mov (ProRes 422 HQ) and webm (VP9) encoded with PyAV, which
    ships with ComfyUI (no ffmpeg binary needed), with `fps` and `crf` widgets
  - Optional `video` (VIDEO) input: written with its own frame rate and audio
    (AAC for mp4/mov, Opus for webm), or as an image sequence for image
    formats; `images` is now optional and one of the two is required
  - Relative mode refuses templates that resolve outside the output directory
  - web/pd_output.js hides widgets that do not apply to the current
    mode/format (built for the Nodes 2.0 renderer, also works on the classic
    canvas)
- PD Output Relative / PD Output Absolute are now deprecated "(legacy)" nodes
  that share PD Output's implementation; existing workflows still load
- All PD Output nodes:
  - Write a sidecar JSON (template, resolved tokens/context, written paths,
    timestamp, ComfyUI prompt), toggled by `save_metadata` (#6)
  - Show a preview of what was written under the node (#8)
  - Outputs `path` (first file or the video), `path_sidecar`, `path_all`
    (every written file, newline-separated), `images` passthrough (#9) and
    `video` (a ComfyUI VIDEO of the written file); `path` stays in slot 0 so
    old `written_path` links keep working
  - EXR output now works (#16): linear float RGB/RGBA written with PyAV's EXR
    encoder, with `exr_precision` (half/float) and `exr_compression`
    (zip/zips/rle/none) options recorded in the sidecar; write failures
    raise an error instead of silently writing nothing

- New OCIO nodes under Pipedream/Color, using OpenColorIO (`opencolorio>=2.3`,
  Pipedream's first dependency, in requirements.txt; imported lazily so the
  other nodes still load without it):
  - PD OCIO Transform (colorspace to colorspace, optional look / inverse look)
  - PD OCIO Display (display/view transform, optional inverse)
  - Config choice: $OCIO environment (built-in ACES studio config when
    unset), built-in ACES studio / cg configs, or a custom config file
  - Float processing keeps values outside 0–1; alpha passes through
  - Dropdowns follow the selected config (web/pd_ocio.js, served by
    `GET /pipedream/ocio/options`); names are validated against the selected
    config at queue time

## 0.1.0

- Initial release
- PD Project Context node
- PD Shot Token node
- PD Output Namer node
- PD Network Output node
- PD Switch node (multi-channel, wildcard)
- PD Wedge node (iteration with optional auto-queue)
- PD Rasterizer node (wedge preview/inspector)
