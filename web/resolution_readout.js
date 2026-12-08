import { app } from "../../scripts/app.js";

// Only our own node classes are affected. No global prototype modifications.
const NODE_KINDS = {
    KREAStudioUpscaleCalculator: "calculator",
    KREAStudioResolutionController: "controller",
};
const initialized = new WeakSet();

// Layout defaults in graph units. Panels scroll if a saved node is smaller.
const PANEL_HEIGHT = { calculator: 310, controller: 460 };
const MIN_WIDTH = 340;

// A CSS file contains the visual language; JS owns data and DOM structure.
// import.meta.url is the URL of THIS module, not the URL of the ComfyUI page.
function loadStylesheet() {
    if (document.getElementById("krea-studio-dashboard-css")) return;
    const link = document.createElement("link");
    link.id = "krea-studio-dashboard-css";
    link.rel = "stylesheet";
    link.href = new URL("./resolution_dashboard.css", import.meta.url).href;
    document.head.append(link);
}

// Small reusable HTML building blocks. textContent treats data as text, not HTML.
function element(tag, className, text) {
    const el = document.createElement(tag);
    el.className = className;
    if (text !== undefined) el.textContent = String(text);
    return el;
}
function tile(label, value, detail = "") {
    const el = element("div", "ks-tile");
    el.append(element("div", "ks-label", label), element("div", "ks-value", value));
    if (detail) el.append(element("div", "ks-detail", detail));
    return el;
}
function grid(...tiles) {
    const el = element("div", "ks-grid");
    el.append(...tiles);
    return el;
}
function hero(label, value, detail) {
    const el = tile(label, value, detail);
    el.className = "ks-hero";
    return el;
}
const fmt = n => Number(n.toPrecision(6)).toString();
const mp = n => `${n.toFixed(3)} MP`;
const dims = (w, h) => `${w} × ${h}`;
const percent = n => `${Number((n * 100).toPrecision(6))}%`;

// Validate the incoming interface contract before we touch the display.
// This is display validation, not a second implementation of Python math.
function validate(data, kind) {
    if (!data || data.schema_version !== 1 || data.kind !== kind) return false;
    const numbers = kind === "calculator" ?
        ["native_scale", "desired_scale", "resize_factor", "pixel_multiplier"] :
        ["native_scale", "desired_scale", "resize_factor", "source_width", "source_height",
            "source_megapixels", "batch_size", "intermediate_width", "intermediate_height",
            "intermediate_megapixels", "intermediate_buffer_gb", "target_width", "target_height", "output_megapixels"];
    if (!numbers.every(k => typeof data[k] === "number" && Number.isFinite(data[k]) && data[k] > 0)) return false;
    if (kind === "controller") {
        return typeof data.aspect_ratio === "string" &&
            ["Scale", "Megapixels", "Long Edge"].includes(data.resolution_mode) &&
            Array.isArray(data.advisories) && data.advisories.every(a => typeof a === "string");
    }
    return true;
}

// SVG is vector drawing: each rectangle is a geometry object, not an image.
// Every stage uses ONE shared drawing scale, so relative sizes and aspect ratios
// stay truthful. Extremely small rectangles may be subpixel; labels remain visible.
function svgElement(tag, attributes, text) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [key, value] of Object.entries(attributes)) el.setAttribute(key, String(value));
    if (text !== undefined) el.textContent = text;
    return el;
}
function diagram(stages) {
    const svg = svgElement("svg", { viewBox: "0 0 300 96", class: "ks-diagram", role: "img",
        "aria-label": stages.map(s => `${s.label}: ${s.detail}`).join("; ") });
    const largest = Math.max(...stages.flatMap(s => [s.w, s.h]));
    const unit = 64 / largest;
    stages.forEach((s, index) => {
        const center = 50 + index * 100;
        const width = s.w * unit, height = s.h * unit;
        svg.append(svgElement("rect", { x: center - width / 2, y: 66 - height, width, height,
            class: `ks-${s.key}-shape` }));
        svg.append(svgElement("text", { x: center, y: 80, "text-anchor": "middle" }, s.label));
        svg.append(svgElement("text", { x: center, y: 92, "text-anchor": "middle" }, s.detail));
    });
    return svg;
}
function advisory(text, warning = false) {
    return element("div", warning ? "ks-advisory ks-warning" : "ks-advisory", text);
}
function header(statusText) {
    const el = element("div", "ks-header");
    el.append(element("div", "ks-brand", "KREA STUDIO / RESOLUTION"),
        element("div", "ks-status", statusText));
    return el;
}
function empty(panel, title, message) {
    panel.replaceChildren(header(title), element("div", "ks-empty", message));
}

function renderCalculator(data) {
    const body = element("div", "ks-body");
    body.append(grid(tile("Native model", `${fmt(data.native_scale)}×`),
        tile("Desired scale", `${fmt(data.desired_scale)}×`)));
    body.append(hero("Automatic resize factor", fmt(data.resize_factor),
        `${percent(data.resize_factor)} of intermediate · approx. ${fmt(data.pixel_multiplier)}× final pixels`));
    // Without an IMAGE input, these are normalized square reference canvases.
    body.append(diagram([
        { key: "source", label: "Source", w: 1, h: 1, detail: "1×" },
        { key: "intermediate", label: "Model", w: data.native_scale, h: data.native_scale, detail: `${fmt(data.native_scale)}×` },
        { key: "target", label: "Target", w: data.desired_scale, h: data.desired_scale, detail: `${fmt(data.desired_scale)}×` },
    ]));
    body.append(element("div", "ks-footer", "Normalized squares; source aspect ratio unknown."));
    return body;
}
function renderController(data) {
    const body = element("div", "ks-body");
    body.append(grid(tile("Source image", dims(data.source_width, data.source_height),
        `${mp(data.source_megapixels)} · ${data.aspect_ratio} · Batch ${data.batch_size}`),
        tile("Native model", `${fmt(data.native_scale)}×`, `Last mode: ${data.resolution_mode}`)));
    body.append(hero("Target resolution", dims(data.target_width, data.target_height), mp(data.output_megapixels)));
    body.append(diagram([
        { key: "source", label: "Source", w: data.source_width, h: data.source_height, detail: mp(data.source_megapixels) },
        { key: "intermediate", label: "Intermediate", w: data.intermediate_width, h: data.intermediate_height, detail: mp(data.intermediate_megapixels) },
        { key: "target", label: "Target", w: data.target_width, h: data.target_height, detail: mp(data.output_megapixels) },
    ]));
    body.append(grid(tile("Resize factor", fmt(data.resize_factor), `${percent(data.resize_factor)} of intermediate (nominal)`),
        tile("Intermediate tensor", `${data.intermediate_buffer_gb.toFixed(3)} GB`, dims(data.intermediate_width, data.intermediate_height))));
    const notices = element("div", "ks-advisories");
    data.advisories.forEach((text, i) => notices.append(advisory(text, i > 0)));
    body.append(notices, element("div", "ks-footer", "RGB float32 tensor, whole batch; not peak memory. Dimensions are planned, not measured output."));
    return body;
}

app.registerExtension({
    name: "KREAStudio.ResolutionReadout", // keep extension identity stable
    nodeCreated(node) {
        const kind = NODE_KINDS[node.comfyClass];
        if (!kind || initialized.has(node)) return;
        if (typeof node.addDOMWidget !== "function") {
            console.warn("[KREA Studio] DOM widgets unavailable; use summary socket.");
            return;
        }
        loadStylesheet();
        const panel = element("div", "krea-dashboard");
        // Preserve scrollability even if the stylesheet fails.
        Object.assign(panel.style, { width: "100%", height: "100%", overflow: "auto" });
        empty(panel, "Awaiting execution", "Queue the workflow to inspect the connected inputs.");
        const height = PANEL_HEIGHT[kind];
        const widget = node.addDOMWidget("krea_readout", "krea_readout", panel, {
            serialize: false, getMinHeight: () => height, getMaxHeight: () => height,
        });
        widget.serialize = false;
        initialized.add(node);

        // The same execution bridge as v0.3. No new API, server, or polling.
        const previous = node.onExecuted;
        node.onExecuted = function (message) {
            previous?.apply(this, arguments);
            const entries = message?.krea_resolution;
            if (!Array.isArray(entries) || !entries.length) return;
            const data = entries[entries.length - 1];
            if (data?.schema_version !== 1 || data.kind !== kind) {
                empty(panel, "Unsupported result format", "Check that the Python and JS package versions match.");
                return;
            }
            try {
                if (!validate(data, kind)) throw new Error("Invalid resolution payload");
                const content = kind === "calculator" ? renderCalculator(data) : renderController(data);
                panel.replaceChildren(header("Last result · not live"), content);
                if (entries.length > 1) panel.append(element("div", "ks-footer", `Showing result ${entries.length} of ${entries.length}`));
                panel.append(element("div", "ks-footer", "Run again after changing inputs."));
            } catch (error) {
                empty(panel, "Unable to display result", "Use the summary socket or check the browser console.");
                console.warn("[KREA Studio] Dashboard error", error);
            }
            this.setDirtyCanvas?.(true, true);
        };
        if (typeof node.computeSize === "function" && typeof node.setSize === "function") {
            const [width, minHeight] = node.computeSize();
            node.setSize([Math.max(node.size[0], width, MIN_WIDTH), Math.max(node.size[1], minHeight)]);
        }
    },
});
