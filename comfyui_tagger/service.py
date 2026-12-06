"""Own one Omokage for the ComfyUI process, started on first use off its event loop."""

import asyncio
import logging
import os
import secrets
from pathlib import Path

logger = logging.getLogger("Tagger")
TAGGER_PREFIX = "/tagger"


class TaggerService:
    def __init__(self, data_dir: Path, public_base_url: str | None = None, origins: list[str] | None = None, factory=None) -> None:
        self.data_dir = data_dir
        self.public_base_url = public_base_url
        self.origins = origins or []
        self.token = secrets.token_urlsafe(32)
        self.factory = factory
        self.server = None
        self.state = "stopped"
        self.error: str | None = None
        self._starting: asyncio.Task[None] | None = None
        self._closing = False

    @property
    def upstream(self) -> str:
        if self.server is None:
            raise RuntimeError("Omokage is not running")
        return self.server.url

    def status(self) -> dict:
        state = self.state if self.server is not None or self.state != "ready" else "failed"
        return {"state": state, "error": self.error if state != "ready" else None}

    async def ensure_started(self) -> None:
        if self._closing:
            raise RuntimeError("Omokage is shutting down")
        if self.status()["state"] == "ready":
            return
        if self._starting is None or self._starting.done():
            self._starting = asyncio.create_task(self._start())
            # Observe the error even when the browser that asked has gone.
            self._starting.add_done_callback(lambda task: task.exception() if not task.cancelled() else None)
        await asyncio.shield(self._starting)

    async def _start(self) -> None:
        self.state, self.error = "starting", None
        try:
            await asyncio.to_thread(self._start_sync)
            self.state = "ready"
        except Exception as exc:
            self.state, self.error = "failed", str(exc)
            logger.exception("Could not start Omokage")
            raise

    def _start_sync(self) -> None:
        from omokage.embed import OmokageServer

        from .settings import overrides

        settings = overrides(self.origins)
        # The command line in the same environment lists and downloads into the same library.
        os.environ["OMOKAGE_MODEL_DIR"] = settings["model_dir"]
        if self.server is not None:
            self.server.stop()
        self.server = (self.factory or OmokageServer)(
            data_dir=self.data_dir,
            host="127.0.0.1",
            port=0,
            token=self.token,
            prefix=TAGGER_PREFIX,
            overrides=settings,
        )
        self.server.start()

    async def close(self) -> None:
        self._closing = True
        if self._starting is not None:
            try:
                await asyncio.shield(self._starting)
            except Exception:
                pass
        await asyncio.to_thread(self.stop_at_exit)
        self.state = "stopped"

    def stop_at_exit(self) -> None:
        """ComfyUI's direct CLI shutdown does not always reach its aiohttp runner's shutdown hooks."""
        server, self.server = self.server, None
        if server is not None:
            server.stop()
