# PD Profiler: how it works

For using the node, see [PD Profiler](../web/docs/PDProfiler.md). This note covers where each number comes from, which ComfyUI internals the node relies on, the sidecar, and using it without the browser.

![PD Profiler chart: Wan 14B at 1280×720, 81 frames, on an emulated 24 GB card](images/profiler_chart.png)

*Wan 2.1 14B (fp8) at 1280×720, 81 frames, budgeted against a 24 GB card. Sampling runs 16.5 GB over, mostly in working memory, so resolution or frame count is the thing to cut, not the model.*

## Code

| File | What it holds |
|------|---------------|
| `core/profiler.py` | The upstream walk, latent shapes, stages, memory formulas, time estimate, the text report (`format_report`), the chart data (`build_chart`) and the sidecar path (`profile_path`). No torch or ComfyUI imports: ComfyUI is reached through a `ComfyEnv`. |
| `core/model_files.py` | safetensors and GGUF header reading (cached by path, size and mtime), diffusion model detection, the VAE families and their decode formulas, text encoder sizes. |
| `core/capture.py` | Measurements during runs (node times, VRAM peaks), the machine's GPU, VRAM and RAM, the models ComfyUI holds. |
| `nodes/profiler.py` | The node, the `ComfyEnv` for the running ComfyUI, and the two routes. |
| `web/pd_profiler.js`, `web/pd_profiler_chart.js` | Buttons, the report panel and the chart. |
| `tests/test_profiler.py` | Standard-library tests with header-only sparse model files. |

## Where each number comes from

**The walk.** The frontend sends the API prompt (`app.graphToPrompt()`), the graph as it will run: subgraphs flattened, bypassed nodes passed through, muted nodes left out. From the profiler's `source`, every link is followed upstream. At a PD Wedge only the selected row's `input_N` is followed: `solo` if set, else the queued row (`pd_wedge_row`), else row 1. A wildcard output (PD Wedge, PD Switch) takes the type of the input it passes on.

**Roles come from socket types, not node names**, so custom node packs are covered when they use ComfyUI's types:

| Role | Rule |
|------|------|
| sampler | returns LATENT, reads a LATENT and a MODEL or GUIDER |
| VAE decode | reads a VAE and a LATENT, returns IMAGE (tiled if the class name says so) |
| VAE encode | reads a VAE and an IMAGE, returns LATENT (tiled if the class name says so) |
| text encoder | reads CLIP, returns CONDITIONING |
| loader | the end of a MODEL / VAE / CLIP / CLIP_VISION chain, read through its file inputs (`unet_name`, `ckpt_name`, `clip_name*`, `vae_name`, `lora_name`) |
| latent source | the end of a LATENT chain |
| API node | the class's `API_NODE` flag, or a class from `comfy_api_nodes` |

**Model files.** Only the header is read: the safetensors JSON table, or the GGUF tensor table (dims reversed to torch order; ComfyUI-GGUF's `comfy.gguf.orig_shape.*` keys restore reshaped tensors). Shape-only stand-ins go through ComfyUI's own `comfy.model_detection.unet_prefix_from_state_dict` and `model_config_from_unet`, which give the model's config class (`WAN21_T2V`, `WAN22_T2V`, ...), latent format, `memory_usage_factor` and inference data types. Diffusers-layout files go through ComfyUI's diffusers detection, as its loader does. When detection fails, or outside ComfyUI, a file-name table (with ComfyUI's memory factors) is used and the report says "guessed from file name". Checkpoints are split by key prefix (`model.diffusion_model.`, `first_stage_model.`, `cond_stage_model.` / `conditioner.` / `text_encoders.`).

**Bytes in memory.** GGUF, scaled fp8, int8 and nvfp4 weights stay as stored. fp32 weights are cast to the inference type. A plain fp8 file is upcast to 16-bit on a GPU without fp8 compute when it fits (ComfyUI's `unet_dtype`). A loader's `weight_dtype` fp8 setting stores every weight with two or more dimensions in 1 byte. A VAE is cast as a whole to its working dtype. Inference and VAE data types come from `comfy.model_management` (`unet_dtype`, `vae_dtype`, `text_encoder_dtype`).

**Latent shape.** `[batch, channels, (length - 1) // temporal + 1, height // spatial, width // spatial]`, with ComfyUI's floor division. Channels come from the model when ComfyUI identified it, else from the VAE. Spatial and temporal compression come from the VAE family. Widgets fed by a constant node or a PD Wedge's `text` / `int` / `float` are resolved; anything computed at run time is reported as "only known at run time". `LatentUpscale`, `LatentUpscaleBy` and `RepeatLatentBatch` along the chain are applied.

**Image size** (for a latent made by VAE Encode, and for RAM) is read back along the IMAGE chain: a node's `width` / `height` widgets, `scale_by`, ComfyUI's Resize Image/Mask (every `resize_type`, with ComfyUI's rounding), a Load Image's file or a PD Load's single image (read from its header). Nodes that pass an image on unchanged (colour, filters, masks) keep the size they receive, as do V3 MatchType nodes. A node that changes size in a way its widgets don't show (Upscale Image using Model, or a custom resizer with other widget names) makes the size "only known at run time".

**Measured sizes.** Each node's output shapes are recorded as it runs (a tensor's shape, a LATENT's `samples` shape), for the last 16 prompts. A shape is reused while the node's inputs and everything upstream of it are unchanged (a hash of classes, values and links), and it wins over the size worked out from widgets: after one run, a custom resizer, a model upscale or a PD Load of an EXR or a sequence has its real size. The shapes also travel with the node times in `properties.pd_profile_timings`, so they survive a restart for nodes that ran in a profiled queue. The report marks a latent "measured in the last run".

**Sampling memory** is `BaseModel.memory_required`, which `comfy/sampler_helpers.estimate_memory` computes for twice the batch (cond and uncond together) and for the batch alone: `batch × prod(spatial dims) × dtype size × 0.01 × memory_usage_factor` MiB with xformers or flash attention, `× 0.15 × memory_usage_factor` MiB otherwise. ComfyUI marks this formula as needing tuning. How it compares with published and measured peaks: [Profiler accuracy](profiler-accuracy.md).

**VAE decode memory** is the family's `memory_used_decode` from `comfy/sd.py` (Wan 2.1, Wan 2.2, LTX-Video, LTX 2.4, HunyuanVideo, HunyuanVideo 1.5, CogVideoX, Hunyuan image VAEs, KL/SD/SDXL/Flux, Flux 2, Qwen-Image 2.1) for one sample, or for one tile with tiled decode (`tile_size`, `temporal_size`).

**Stages and verdicts.** Text encode is the weights. Each sampler is weights + sampling + latent. Each VAE encode is weights + ComfyUI's `memory_used_encode` for one image (or one video). Each decode is weights + decode memory. ComfyUI frees only what the next load needs, so the peak is the largest stage. The verdicts follow ComfyUI's `load_models_gpu`: a model's weights get the VRAM budget minus the larger of `minimum_inference_memory()` (0.8 GiB plus the OS margin, which `--reserve-vram` replaces) and the batch-1 sampling estimate plus the margin, less the latents.

- **fits:** weights and the batch-2 estimate fit. When only the batch-1 estimate fits, cond and uncond run one at a time, and the stage says so (cfg 1 always uses the batch-1 estimate).
- **offloads N** / **streams N** (Dynamic VRAM): N of the weights stay in RAM and are cast or paged in as needed. Slower, not a failure.
- **over budget:** the batch-1 estimate, the latents and the OS margin alone, with no weights at all, are over the card; likely out of memory.
- **falls back to tiled decode / encode:** the decode or encode memory itself doesn't fit. ComfyUI then tiles after an out-of-memory error (512 px tiles for images, 256 px for video VAEs), so the stage counts one tile and the report gives the untiled figure. VAE weights are offloaded first, except LTX 2.4's. A tiled node whose one tile still doesn't fit reads **tiled**.

**RAM** is all model weights in the branch (the memory-mapped files at stored size under Dynamic VRAM) plus the images: every IMAGE output upstream whose size is known (ComfyUI keeps each node's output, so a large loaded image and its resized copy both count) and the decoded frames (`width × height × 3 × 4` bytes per frame, float32; 4 channels for RGBA VAEs).

**No GPU.** On a machine without one, the GPU formulas and 16-bit data types are used, since the numbers are only useful for a machine that has a GPU. Set `vram_gb` to budget against a card.

## Time

Measured node times come back with each run. The frontend merges them into the node's `properties.pd_profile_timings`, so they're saved with the workflow, and sends them with each **profile**. Samplers are scaled by steps (effective steps for `KSamplerAdvanced`; the scheduler's for custom samplers) and linearly by latent tokens. Linear scaling is rough when the size changes, and the report says when it scaled.

With wedges, a node runs every job when it is downstream of a wedge or on a row's branch; everything else runs once per queue. The total is `once + jobs × per job`. Nodes not measured yet (new, or cached in the measured run) are counted and left out.

## Measured runs

ComfyUI creates a `comfy_execution.progress.ProgressRegistry` for each prompt and calls its handlers' `start_handler` / `finish_handler` around every node. `core/capture.py` wraps the registry's constructor to register a read-only handler on each new registry whose prompt has an enabled PD Profiler (other prompts are left alone). It records:

- wall-clock seconds per node, or "cached";
- each node's output shapes (ComfyUI's `execution.get_output_data` is wrapped to read them; this part is kept for every prompt, as it touches no GPU state);
- the prompt's VRAM peak (`torch.cuda.max_memory_allocated`, reset when the registry is created at prompt start);
- with `vram_per_node` on any profiler in the prompt: each node's peak, by resetting the peak counter at each node start.

Nothing ComfyUI does or sends changes. On a ComfyUI without the registry, runs carry no measurements and the report says so. The last 8 runs are kept.

The profiler is an output node cached like any other: ComfyUI re-runs it when its widgets or anything upstream changes, and otherwise reuses the last result (report, sidecar and EXR metadata), so a PD Save it feeds doesn't write again on an unchanged queue. Its `source` input is lazy: with `enabled` off the input isn't requested, so a branch that only feeds the profiler doesn't run.

## Sidecar

With `export_sidecar` on, each run writes JSON:

- `path` is a file → `<folder>/<stem>.profile.json`. For an image format, a trailing frame number is dropped (`.1001`, or the `sequence.frame_separator` setting), matching PD Save's own sidecar. For PD Save's `path_all`, the first line is used.
- `path` is a folder → `<folder>/profile_<YYYYmmdd_HHMMSS>.json`.
- empty → `output/pipedream_profiles/profile_<YYYYmmdd_HHMMSS>.json`.

```json
{
  "node": "PDProfiler",
  "prompt_id": "...",
  "written": "2026-11-24 21:33:39",
  "settings": "settings: facility (none), user (none)",
  "profile": { "budget": {}, "models": [], "latents": [], "stages": [], "peak": {}, "ram": {},
               "wedge": {}, "time": {}, "api_nodes": [], "warnings": [], "notes": [] },
  "measured": { "nodes": [{"node", "label", "seconds", "cached", "vram_peak"}],
                "vram_peak": 0, "vram_reserved": 0, "loaded_models": [], "source": "...", "job": "2 of 3" },
  "timings": { "<node id>": {"seconds", "class", "steps", "tokens", "at"} }
}
```

Byte values are plain numbers in bytes.

## EXR metadata output

The node's one output is the profile as EXR metadata (`profile_metadata` in `core/profiler.py`), every name under `<exr.metadata_prefix>profiler/`:

| Name | Type | |
|------|------|-|
| `profiled_at`, `prompt_id`, `gpu` | string | |
| `vram_budget_gb`, `ram_budget_gb` | float | the budget used |
| `emulated` | int | 1 when `vram_gb` / `ram_gb` emulate another machine |
| `peak_vram_estimate_gb`, `peak_stage` | float, string | the largest stage |
| `stage_<n>` | string | e.g. `sample #7 KSampler: 25.10 GB (models 13.30 GB, working 11.80 GB, latents 0.008 GB), offloads` |
| `latent`, `latent_size`, `latent_frames` | string, string, int | `[1, 16, 21, 60, 104]`, `832x480`, `81` |
| `model_<n>`, `lora_<n>` | string | role and full file path |
| `api_nodes` | string | when any are upstream |
| `time_estimate_s`, `jobs` | float, int | when node times are known |
| `time_upstream_s`, `measured_peak_vram_gb`, `wedge_job` | float, float, string | what this run measured |

With `enabled` off the output is empty metadata. To feed PD Save, branch the profiler off before PD Save: a profiler after PD Save reading back into it would be a loop.

## Without the browser

`POST /pipedream/profiler/evaluate` with `{"prompt": <API prompt>, "node_id": "<profiler id>", "timings": {...}}` returns `{"text", "report", "chart"}` (`timings` is optional). The budget comes from the profiler's `vram_gb` / `ram_gb` in the prompt. A prompt without a PD Profiler can still be profiled by adding one:

```python
prompt["profiler"] = {"class_type": "PDProfiler", "inputs": {"source": ["<node id>", 0], "vram_gb": 16.0}}
report = post("/pipedream/profiler/evaluate", {"prompt": prompt, "node_id": "profiler"})
```

`GET /pipedream/profiler/machine` returns `{"gpu", "vram", "ram"}` in bytes.

Queued through `/prompt` (scripts, Deadline), the profiler runs like any output node: with `export_sidecar` on, each render leaves a `.profile.json` beside its output, a per-shot record of time and memory.

## Limits

The full accuracy review, with sources: [Profiler accuracy](profiler-accuracy.md); every formula on one table: [Formulas at a glance](profiler-accuracy.md#formulas-at-a-glance).

- Memory figures are ComfyUI's own estimates, not measurements; compare them with a measured run's peak on your hardware.
- Text encoder activations, LoRA patch memory and custom samplers that manage their own memory (WanVideoWrapper, for example) aren't modelled. A sampler built on other socket types isn't recognised as a stage.
- Latent sizes computed at run time (from a loaded image's size or a maths node) aren't known before a run.
- Time scales linearly with steps and tokens.
