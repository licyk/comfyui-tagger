import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";
import { createTaggerDialog } from "./dialog.js";
import { hasActionBar } from "./frontend.js";

// ComfyUI's design system carries this one: an image with text written beside it, the Tagger's work.
// The size belongs to the icon: the frontend sets none on a button's icon of its own.
const ICON = "icon-[comfy--image-captioning] size-4";
import { readStartupResponse } from "./startup.js";

const translations = {
    en: {
        title: "Image Tagger", maximize: "Maximize", restore: "Restore", close: "Close", retry: "Retry", newTab: "Open in new tab",
        loading: "Starting Omokage…", failed: "Unable to open the Tagger.",
        unavailable: "The interface did not load. Check the ComfyUI log and retry.",
        framing: "The browser refused to embed the interface. A reverse proxy is sending X-Frame-Options: deny "
            + "or a Content-Security-Policy frame-ancestors rule for this address. Allow same-origin embedding "
            + "(X-Frame-Options: SAMEORIGIN, or frame-ancestors 'self'), or use Open in new tab.",
        startup: {
            notJson: "The server returned a non-JSON response.",
            missing: "The extension startup endpoint was not found. Restart ComfyUI and check its extension loading log and proxy routes.",
            denied: "The startup request was denied or redirected to login. Check authentication and the configured public Tagger URL when using a reverse proxy.",
            unexpected: "The request did not return an Omokage startup result. Check whether a proxy or frontend page is handling this address.",
            server: "The backend could not start Omokage. Check the ComfyUI log for the underlying error.",
        },
    },
    zh: {
        title: "图片标注", maximize: "最大化", restore: "还原", close: "关闭", retry: "重试", newTab: "在新标签页打开",
        loading: "正在启动 Omokage…", failed: "无法打开 Tagger。",
        unavailable: "界面未能加载，请检查 ComfyUI 日志后重试。",
        framing: "浏览器拒绝嵌入该界面。反向代理为该地址返回了 X-Frame-Options: deny 或 "
            + "Content-Security-Policy 的 frame-ancestors 限制。请允许同源嵌入"
            + "（X-Frame-Options: SAMEORIGIN 或 frame-ancestors 'self'），或使用“在新标签页打开”。",
        startup: {
            notJson: "服务器返回的内容不是 JSON。",
            missing: "未找到扩展启动接口。请重启 ComfyUI，并检查扩展加载日志和反向代理路由。",
            denied: "启动请求被拒绝或被重定向到登录页。请检查登录状态；使用反向代理时，请核对配置的 Tagger 外部地址。",
            unexpected: "该地址没有返回 Omokage 启动结果，请检查请求是否被代理或前端页面接管。",
            server: "后端未能启动 Omokage，请检查 ComfyUI 日志中的具体错误。",
        },
    },
};

function text() {
    const locale = app.extensionManager?.setting?.get("Comfy.Locale") || navigator.language;
    return translations[String(locale).startsWith("zh") ? "zh" : "en"];
}

let panel;
function open() {
    panel ??= createTaggerDialog({
        text: text(),
        url: () => api.fileURL("/tagger/#/inspect"),
        standaloneUrl: () => api.fileURL("/tagger-extension/open"),
        start: async () => {
            const response = await api.fetchApi("/tagger-extension/start", { method: "POST" });
            await readStartupResponse(response, api.apiURL("/tagger-extension/start"), text().startup);
        },
    });
    return panel.open();
}

// Older frontends have no action bar API; their top menu takes a ComfyButton instead.
async function addLegacyButton() {
    try {
        const [{ ComfyButton }, { ComfyButtonGroup }] = await Promise.all([
            import("../../scripts/ui/components/button.js"),
            import("../../scripts/ui/components/buttonGroup.js"),
        ]);
        const icon = document.createElement("i");
        icon.className = `${ICON} comfy-tagger-icon`;
        icon.setAttribute("aria-hidden", "true");
        const button = new ComfyButton({
            action: () => void open(), tooltip: text().title, content: icon,
            classList: "comfyui-button comfyui-menu-mobile-collapse comfy-tagger-button",
        });
        button.element.setAttribute("aria-label", text().title);
        const group = new ComfyButtonGroup(button.element);
        app.menu.settingsGroup.element.before(group.element);
        return true;
    } catch {
        return false;
    }
}

app.registerExtension({
    name: "ComfyUI.Tagger",
    commands: [{ id: "ComfyUI.Tagger.Open", label: "Open Tagger", function: open }],
    menuCommands: [{ path: ["Tools"], commands: ["ComfyUI.Tagger.Open"] }],
    async setup() {
        const style = document.createElement("link");
        style.rel = "stylesheet";
        style.href = new URL("./tagger.css", import.meta.url).href;
        document.head.append(style);
        // Newer frontends log every import of the deprecated legacy button modules.
        const legacy = !hasActionBar(window.__COMFYUI_FRONTEND_VERSION__) && app.menu?.settingsGroup?.element;
        if (!legacy || !(await addLegacyButton())) {
            app.registerExtension({
                name: "ComfyUI.Tagger.Toolbar",
                actionBarButtons: [{
                    icon: ICON, tooltip: text().title,
                    class: "comfy-tagger-button comfy-tagger-toolbar-button",
                    onClick: () => void open(),
                }],
            });
        }
    },
});
