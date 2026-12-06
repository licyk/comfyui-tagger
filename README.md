# ComfyUI Tagger

[中文说明](README-zh.md)

Tag and caption images from inside ComfyUI, powered by [Omokage](https://github.com/licyk/Omokage).

Open the workbench with the **tag** button on the toolbar (tooltip: **Image Tagger**), or **Tools →
Open Tagger**. Tag with the WD taggers, caption with BLIP, GIT, BLIP-2, a visual chat model or an
sd-scripts checkpoint; interrogate one image or a folder on the machine ComfyUI runs on; review each
result; and write it beside the image as a caption file.

- Closing the window keeps its state and keeps a run going.
- **A folder is interrogated as a whole**, each caption written where it belongs: replace, keep, fill
  what is empty, before or after what is there. This is what a ComfyUI user has to hand — the folder of
  images a LoRA is about to be trained on.
- One Omokage per ComfyUI process, started on first use and never during start-up.
- Reuses the dependency installation framework from [ComfyUI-HakuImg](https://github.com/licyk/ComfyUI-HakuImg).

## Install

From the ComfyUI directory:

```bash
git clone https://github.com/licyk/comfyui-tagger.git custom_nodes/comfyui-tagger
```

Restart ComfyUI and refresh the browser. The prestartup script installs Omokage into ComfyUI's own
Python interpreter when it is missing.

## Use

The dialog opens the workbench at `/tagger/`. The first model downloads when chosen; the taggers need
Omokage's ONNX Runtime extra, the caption models its torch extra. Extension data — settings, the
database, downloaded models — lives in `data/` beside the extension.

The workbench runs in a same-origin iframe, so Omokage's socket and its own cookie reach it without
exposing Omokage's token to the page. **Open in new tab** is always in the dialog header.

## Remote access

The browser only ever talks to ComfyUI. Omokage itself binds a random loopback port and is reached
through ComfyUI's `/tagger/` path with a token only the backend holds. The proxy carries streaming HTTP
responses, WebSocket and Socket.IO polling, so a run's results arrive as they are produced.

Forward the whole ComfyUI deployment, including WebSocket upgrades. For a reverse proxy that rewrites
`Origin`, or for Omokage's own OAuth callbacks, set its public address:

```bash
export COMFYUI_TAGGER_PUBLIC_BASE_URL=https://example.com/comfy/tagger
```

ComfyUI's authentication covers the Tagger: there is no separate login. A restrictive
`frame-ancestors` from a proxy still blocks the embed; the dialog says so and offers the new tab.

Set `COMFYUI_TAGGER_AUTO_INSTALL=0` to manage dependencies by hand. Logging follows
`COMFYUI_TAGGER_LOGGER_NAME`, `COMFYUI_TAGGER_LOGGER_LEVEL` (default `20`) and
`COMFYUI_TAGGER_LOGGER_COLOR` (`0` disables colour).

## Development

```bash
uv venv .venv --python 3.11
uv pip install --python .venv/bin/python -e ../Omokage pytest pytest-asyncio onnx onnxruntime aiohttp
.venv/bin/python -m pytest -q
ruff check . && ruff format --check .
ty check                                   # reads ../ComfyUI and ../Omokage
node --check js/tagger.js && node --check js/dialog.js && node --check js/standalone.js
```

The tests drive the real Omokage behind the real proxy: the workbench with its assets, its socket, a
run, and a folder whose captions are written — in aiohttp's own test server and, for the browser test,
in a server on its own thread.

Licensed under [GPL-3.0-only](LICENSE).
