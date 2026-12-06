"""The workbench in a real browser, reached through ComfyUI's own aiohttp server."""

import threading
import time

import httpx
import pytest
from aiohttp import web
from PIL import Image
from playwright.sync_api import Error, expect, sync_playwright

from comfyui_tagger.proxy import TaggerProxy
from comfyui_tagger.service import TaggerService


def launch(playwright):
    try:
        return playwright.chromium.launch()
    except Error as error:
        pytest.skip(f"no browser to drive (python -m playwright install chromium): {str(error).splitlines()[0]}")


def choose(page, label, option):
    page.get_by_label(label, exact=True).first.click()
    page.wait_for_timeout(250)
    page.locator("md-select-option").filter(has_text=option).last.click()
    page.wait_for_timeout(150)


def test_a_folder_is_captioned_through_comfyui(tmp_path, tiny_tagger):
    """ComfyUI's server in a thread of its own, as it runs in production, and the page it serves."""
    loop_ready = threading.Event()
    state = {}

    def serve():
        import asyncio

        async def run():
            service = TaggerService(tmp_path / "data")
            proxy = TaggerProxy(service)
            app = web.Application(client_max_size=16 * 1024 * 1024)
            app.router.add_post("/tagger-extension/start", proxy.start)
            app.router.add_route("*", "/tagger/{tail:.*}", proxy.handle)
            runner = web.AppRunner(app)
            await runner.setup()
            site = web.TCPSite(runner, "127.0.0.1", 0)
            await site.start()
            port = site._server.sockets[0].getsockname()[1]
            state["url"] = f"http://127.0.0.1:{port}"
            state["stop"] = asyncio.Event()
            loop_ready.set()
            await state["stop"].wait()
            await proxy.close()
            await service.close()
            await runner.cleanup()

        state["loop"] = asyncio.new_event_loop()
        state["loop"].run_until_complete(run())

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    assert loop_ready.wait(20), "ComfyUI's server did not start"
    folder = tmp_path / "training"
    folder.mkdir()
    for name in ("one.png", "two.png"):
        Image.new("RGB", (224, 224), (255, 0, 0)).save(folder / name)
    try:
        with httpx.Client(base_url=state["url"]) as client:
            assert client.post("/tagger-extension/start").json()["state"] == "ready"
        with sync_playwright() as playwright, launch(playwright) as browser:
            page = browser.new_page(locale="en")
            page.goto(state["url"] + "/tagger/#inspect")
            page.get_by_text("A folder on the server", exact=True).click()
            choose(page, "Caption files beside the images", "Replace it")
            path = page.get_by_label("Folder path", exact=True)
            path.fill(str(folder))
            path.press("Enter")
            expect(page.get_by_text("2 images in this folder")).to_be_visible(timeout=15000)
            page.get_by_role("button", name="Start interrogation").click()
            expect(page.locator(".result")).to_have_count(2, timeout=60000)
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline and not all((folder / name).is_file() for name in ("one.txt", "two.txt")):
                time.sleep(0.1)
            assert [name for name in ("one.txt", "two.txt") if (folder / name).is_file()] == ["one.txt", "two.txt"]
    finally:
        state["loop"].call_soon_threadsafe(state["stop"].set)
        thread.join(timeout=30)
