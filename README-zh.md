# ComfyUI Tagger

[English](README.md) | 中文说明

在 ComfyUI 里直接给图片打标签、写描述，由 [Omokage](https://github.com/licyk/Omokage) 驱动。

用工具栏上的**标签**按钮（提示文字为 **图片标注**）打开工作台，也可以走 **工具（Tools）→
打开 Tagger**。用 WD 系列模型打标签，用 BLIP、GIT、BLIP-2、视觉对话模型或 sd-scripts 检查点写
描述；可以处理单张图片，或 ComfyUI 所在机器上的整个文件夹；逐条查看结果，并把它作为描述文件写在
图片旁边。

- 关闭窗口后状态保留，正在运行的任务不会中断。
- **整目录一次性处理**，描述按需要写在图片旁边：覆盖、保留、只补空缺、加在前面或后面。这正是
  ComfyUI 用户手边的东西——准备训练 LoRA 的那个图片文件夹。
- 一个 ComfyUI 进程只有一个 Omokage，首次使用时才启动，启动阶段不做任何模型扫描。
- 复用 [ComfyUI-HakuImg](https://github.com/licyk/ComfyUI-HakuImg) 的依赖安装框架。

## 安装

在 ComfyUI 目录下：

```bash
git clone https://github.com/licyk/comfyui-tagger.git custom_nodes/comfyui-tagger
```

重启 ComfyUI 并刷新浏览器。启动前的脚本会把缺失的 Omokage 装进 ComfyUI 自己的 Python 解释器。

## 使用

对话框打开的是 `/tagger/` 下的工作台。选中模型时才开始下载；打标签需要 Omokage 的 ONNX Runtime
附加组件，写描述需要它的 torch 附加组件。扩展数据——设置、数据库、下载的模型——都在扩展目录下的
`data/`。

工作台运行在同源 iframe 中，因此 Omokage 的 socket 与它自己的 cookie 都能直接到达页面，而 Omokage
的 token 不会交给页面。对话框标题栏始终提供**在新标签页打开**。

## 远程访问

浏览器只与 ComfyUI 通信。Omokage 自身绑定随机回环端口，通过 ComfyUI 的 `/tagger/` 路径访问，token
只存在于后端。代理支持流式 HTTP 响应、WebSocket 和 Socket.IO 轮询，所以运行结果会实时到达。

反向代理需要转发整个 ComfyUI 部署，包括 WebSocket 升级。若代理会改写 `Origin`，或需要使用
Omokage 自己的 OAuth 回调，请设置它的外部地址：

```bash
export COMFYUI_TAGGER_PUBLIC_BASE_URL=https://example.com/comfy/tagger
```

ComfyUI 的认证覆盖 Tagger，没有额外的登录。代理设置的 `frame-ancestors` 限制仍会阻止嵌入，对话框
会提示原因并提供新标签页打开。

设置 `COMFYUI_TAGGER_AUTO_INSTALL=0` 可手动管理依赖。日志由 `COMFYUI_TAGGER_LOGGER_NAME`、
`COMFYUI_TAGGER_LOGGER_LEVEL`（默认 `20`）和 `COMFYUI_TAGGER_LOGGER_COLOR`（`0` 关闭颜色）控制。

## 开发

```bash
uv venv .venv --python 3.11
uv pip install --python .venv/bin/python -e ../Omokage pytest pytest-asyncio onnx onnxruntime aiohttp
.venv/bin/python -m pytest -q
ruff check . && ruff format --check .
ty check                                   # 会读取 ../ComfyUI 与 ../Omokage
node --check js/tagger.js && node --check js/dialog.js && node --check js/standalone.js
```

测试跑的是真实代理后面的真实 Omokage：带资源的工作台、它的 socket、一次真实运行，以及一个描述确实
被写出的文件夹——既在 aiohttp 自带的测试服务器里，也在浏览器测试中那个独立线程的服务器上。

许可证：[GPL-3.0-only](LICENSE)。
