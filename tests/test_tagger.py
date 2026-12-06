"""The Tagger behind ComfyUI's server: one Omokage, its own token, the real workbench."""

import asyncio
import re

from PIL import Image


async def start(client):
    response = await client.post("/tagger-extension/start")
    assert response.status == 200, await response.text()
    assert (await response.json())["state"] == "ready"


async def test_one_omokage_served_below_comfyuis_path(tagger):
    service, _, client, _ = tagger
    assert (await (await client.get("/tagger-extension/status")).json())["state"] == "stopped"
    await asyncio.gather(*(start(client) for _ in range(4)))
    url = service.upstream
    await start(client)
    assert service.upstream == url
    meta = await client.get("/tagger/api/v1/meta")
    assert meta.status == 200 and (await meta.json())["name"] == "Omokage"
    page = await client.get("/tagger/")
    assert page.status == 200 and "Omokage" in await page.text()
    handshake = await client.get("/tagger/socket.io/", params={"EIO": "4", "transport": "polling"})
    assert handshake.status == 200 and (await handshake.text()).startswith('0{"sid":')


async def test_the_workbench_is_served_with_its_assets(tagger):
    _, _, client, _ = tagger
    await start(client)
    html = await (await client.get("/tagger/")).text()
    refs = re.findall(r'(?:src|href)="\./([^"]+)"', html)
    assert refs
    for ref in refs:
        response = await client.get("/tagger/" + ref)
        assert response.status == 200, ref


async def test_a_run_reaches_its_result_through_the_proxy(tagger):
    _, _, client, tmp_path = tagger
    await start(client)
    image = tmp_path / "red.png"
    Image.new("RGB", (224, 224), (255, 0, 0)).save(image)
    form = {"options": '{"model":"wd-vit-v3","device":"cpu"}'}
    response = await client.post("/tagger/api/v1/runs", data={**form, "images": open(image, "rb")})
    assert response.status == 200, await response.text()
    run = await response.json()
    assert run["status"] == "completed" and run["items"][0]["type"] == "item.result", run


async def test_a_folder_run_writes_the_caption_beside_the_image(tagger):
    import json

    _, _, client, tmp_path = tagger
    await start(client)
    folder = tmp_path / "photos"
    folder.mkdir()
    Image.new("RGB", (224, 224), (0, 255, 0)).save(folder / "green.png")
    response = await client.post(
        "/tagger/api/v1/runs",
        data={"options": '{"model":"wd-vit-v3","device":"cpu"}', "save": "overwrite", "source": json.dumps({"folder": str(folder)})},
    )
    run = await response.json()
    assert run["status"] == "completed" and run["items"][0]["write_status"] == "saved", run
    assert (folder / "green.txt").is_file()


async def test_the_landing_page_starts_omokage(tagger):
    """The page a new tab opens: it posts to the start endpoint and then goes to the workbench."""
    _, _, client, _ = tagger
    page = await client.get("/tagger-extension/open")
    assert page.status == 200 and "open.js" in await page.text()
    script = await client.get("/tagger-extension/open.js")
    assert script.status == 200 and "./start" in await script.text()
