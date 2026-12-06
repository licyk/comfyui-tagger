"""Register the Tagger with ComfyUI's V3 extension lifecycle."""

import atexit
from pathlib import Path
from urllib.parse import urlsplit

from comfy_api.latest import ComfyExtension

from .proxy import TaggerProxy
from .runtime.config import public_base_url
from .service import TaggerService


class TaggerExtension(ComfyExtension):
    async def get_node_list(self) -> list:
        return []

    async def on_load(self) -> None:
        import folder_paths
        from server import PromptServer

        server = getattr(PromptServer, "instance")
        if getattr(server, "_tagger_extension", None) is not None:
            return

        origins = [origin.strip().rstrip("/") for origin in (public_base_url() or "").split(",") if origin.strip()]
        service = TaggerService(Path(folder_paths.get_system_user_directory("tagger")), public_base_url(), origins)
        # Omokage answers at a loopback address; a host name may reach it only when the public URL names one.
        hosts = {"127.0.0.1", "localhost", "::1"}
        if service.public_base_url and (hostname := urlsplit(service.public_base_url).hostname):
            hosts.add(hostname)
        proxy = TaggerProxy(service, hosts)
        server.routes.get("/tagger-extension/status")(proxy.status)
        server.routes.post("/tagger-extension/start")(proxy.start)
        server.routes.get("/tagger-extension/open")(proxy.open_page)
        server.routes.get("/tagger-extension/open.js")(proxy.open_script)
        server.routes.get("/tagger")(proxy.handle)
        server.routes.route("*", "/tagger/{tail:.*}")(proxy.handle)

        async def shutdown(_app) -> None:
            await proxy.close()
            await service.close()
            atexit.unregister(service.stop_at_exit)

        server.app.on_shutdown.append(shutdown)
        atexit.register(service.stop_at_exit)
        server._tagger_extension = (service, proxy)
