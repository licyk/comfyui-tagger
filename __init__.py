"""ComfyUI entry point; the Tagger is provided without workflow nodes."""


async def comfy_entrypoint():
    from .comfyui_tagger.extension import TaggerExtension

    return TaggerExtension()


WEB_DIRECTORY = "./js"
__all__ = ["WEB_DIRECTORY", "comfy_entrypoint"]
