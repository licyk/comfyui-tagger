"""The real Omokage behind the Tagger's aiohttp proxy, as ComfyUI registers it."""

import sys
from pathlib import Path

import pytest
import pytest_asyncio
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from comfyui_tagger.proxy import TaggerProxy  # noqa: E402
from comfyui_tagger.service import TaggerService  # noqa: E402


@pytest.fixture
def tiny_tagger(tmp_path, monkeypatch):
    """A tiny tagger the run API can really load: a pure colour scores for its own colour."""
    import onnx
    from omokage.core.models.catalog import manifest
    from onnx import TensorProto, helper

    monkeypatch.setenv("OMOKAGE_MODEL_DIR", str(tmp_path / "models"))
    model = manifest()[0]["wd-vit-v3"]
    directory = model.directory()
    directory.mkdir(parents=True, exist_ok=True)
    pixels = helper.make_tensor_value_info("pixels", TensorProto.FLOAT, [1, 3, 1, 1])
    scores = helper.make_tensor_value_info("scores", TensorProto.FLOAT, [1, 3])
    graph = helper.make_graph([helper.make_node("Flatten", ["pixels"], ["scores"])], "tagger", [pixels], [scores])
    onnx.save(helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)], ir_version=8), directory / model.files[0])
    (directory / model.files[1]).write_text("name,category\nblue,0\ngreen,0\nred,4\n", encoding="utf-8")


@pytest_asyncio.fixture
async def tagger(tmp_path, tiny_tagger):
    service = TaggerService(tmp_path / "data")
    proxy = TaggerProxy(service)
    app = web.Application(client_max_size=16 * 1024 * 1024)
    app.router.add_get("/tagger-extension/status", proxy.status)
    app.router.add_post("/tagger-extension/start", proxy.start)
    app.router.add_get("/tagger-extension/open", proxy.open_page)
    app.router.add_get("/tagger-extension/open.js", proxy.open_script)
    app.router.add_get("/tagger", proxy.handle)
    app.router.add_route("*", "/tagger/{tail:.*}", proxy.handle)
    client = TestClient(TestServer(app))
    await client.start_server()
    try:
        yield service, proxy, client, tmp_path
    finally:
        await proxy.close()
        await service.close()
        await client.close()
