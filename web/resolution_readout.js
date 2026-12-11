import { app } from "../../scripts/app.js";
import { element, tile, grid, hero, advisory, header, loadStylesheet } from "./shared/components.js";
import { fmt, mp, dims, percent } from "./shared/formatting.js";
import { registerPreferences, preferences } from "./shared/settings.js";
import { createLayout } from "./shared/layout.js";
import { observeInstrument, instrumentVisible, instrumentError } from "./shared/lifecycle.js";
import { loaderOrigin, dependencySnapshot } from "./shared/dependencies.js";

registerPreferences(app);

// Only our own node classes are affected. No global prototype modifications.
const NODE_KINDS = {
    KREAStudioUpscaleCalculator: "calculator",
    KREAStudioResolutionController: "controller",
    WulfgaardResolutionControllerSimple: "controller",
};
const initialized = new WeakSet();

// Layout defaults in graph units. Panels scroll if a saved node is smaller.
const PANEL_HEIGHT = { calculator: 355, controller: 515 };
const MIN_WIDTH = 340;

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
        tile("Native model", `${fmt(data.native_scale)}×`, `Mode: ${data.resolution_mode}`)));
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

// A preview is deliberately conditional on the last executed loader values.
// A filename is an identity hint, NEVER a source of native-scale metadata.
const TARGETS = { Scale: "target_scale", Megapixels: "target_megapixels", "Long Edge": "target_long_edge" };
const widgetByName = (node, name) => node.widgets?.find(w => w.name === name);
const inputIndex = (node, name) => node.inputs?.findIndex(i => i.name === name) ?? -1;
const linked = (node, name) => {
    const index = inputIndex(node, name);
    return index >= 0 && node.inputs[index].link != null;
};
function localValue(node, name) {
    const w = widgetByName(node, name);
    if (!w || linked(node, name) || w.connectionSuppressed || w.type === "converted-widget") return undefined;
    return w.value;
}
function directLoader(node, name, classType, widgetName) {
    const index = inputIndex(node, name);
    if (index < 0 || !linked(node, name)) return null;
    const upstream = loaderOrigin(node, index);
    if (!upstream || upstream.comfyClass !== classType || (upstream.mode ?? 0) !== 0) return null;
    const value = localValue(upstream, widgetName);
    return typeof value === "string" ? { id: String(upstream.id), value } : null;
}
function readContext(node, kind) {
    const model = directLoader(node, "upscale_model", "UpscaleModelLoader", "model_name");
    if (kind === "calculator") return { upscale_model: model };
    return { upscale_model: model, image: directLoader(node, "image", "LoadImage", "image") };
}
function sameContext(a, b, kind) {
    const keys = kind === "calculator" ? ["upscale_model"] : ["upscale_model", "image"];
    return !!a && !!b && keys.every(k => a[k]?.id === b[k]?.id && a[k]?.value === b[k]?.value && a[k]?.id != null);
}
function readSettings(node, kind) {
    if (kind === "calculator") {
        const desired = localValue(node, "desired_scale");
        return typeof desired === "string" ? { desired_scale: desired } : null;
    }
    const mode = localValue(node, "resolution_mode");
    if (!Object.hasOwn(TARGETS, mode)) return null;
    const key = TARGETS[mode];
    const value = localValue(node, key);
    return typeof value === "number" ? { resolution_mode: mode, [key]: value } : null;
}
function sameSettings(current, previous) {
    return !!current && !!previous && Object.entries(current).every(([key, value]) => value === previous[key]);
}
// Python round() uses ties-to-even; JS Math.round() does not. Match Python.
function roundEven(value) {
    const lower = Math.floor(value);
    const fraction = value - lower;
    return fraction === 0.5 ? lower + lower % 2 : Math.round(value);
}
function planPreview(data, settings, kind) {
    let scale;
    if (kind === "calculator") {
        if (!["1×", "1.25×", "1.5×", "2×", "3×", "4×"].includes(settings.desired_scale)) throw Error("Select a supported target scale.");
        scale = Number(settings.desired_scale.replace("×", ""));
        const factor = scale / data.native_scale;
        if (factor < .01 || factor > 8) throw Error("Resize factor outside 0.01–8.0.");
        return { ...data, desired_scale: scale, resize_factor: factor, pixel_multiplier: scale ** 2 };
    }
    const mode = settings.resolution_mode, value = settings[TARGETS[mode]];
    const w = data.source_width, h = data.source_height;
    const valid = Number.isFinite(value) && (mode === "Scale" ? value >= .01 && value <= 8 :
        mode === "Megapixels" ? value >= .01 && value <= 256 : Number.isInteger(value) && value >= 1 && value <= 16384);
    if (!valid) throw Error("Target is outside the allowed range.");
    if (mode === "Scale") scale = value;
    else if (mode === "Megapixels") scale = Math.sqrt(value * 1000000 / (w * h));
    else scale = value / Math.max(w, h);
    let tw = Math.max(1, roundEven(w * scale)), th = Math.max(1, roundEven(h * scale));
    if (mode === "Long Edge") { if (w >= h) tw = value; else th = value; }
    if (Math.max(tw, th) > 16384) throw Error(`Requested ${dims(tw, th)} exceeds 16,384 pixels per edge.`);
    const factor = scale / data.native_scale;
    const advisories = [factor < 1 ? "Downsample the model output." : factor > 1 ? "Additional conventional resizing required." : "Target matches the native model scale."];
    if (data.intermediate_buffer_gb >= 1) advisories.push("Intermediate RGB float32 tensor alone is at least 1 GB.");
    if (factor < .01 || factor > 8) advisories.push("Factor outside ImageScaleBy widget range; use explicit dimensions.");
    return { ...data, resolution_mode: mode, desired_scale: scale, resize_factor: factor,
        target_width: tw, target_height: th, output_megapixels: tw * th / 1000000, advisories };
}

// On current frontends the native visibility property preserves widget type and
// serialization. Older versions keep all controls visible. Never hide linked
// targets or touch widget values, types, callbacks, node colors or titles.
function contextualControls(node, kind, owned, enabled) {
    if (kind !== "controller") return;
    const mode = localValue(node, "resolution_mode");
    for (const [m, name] of Object.entries(TARGETS)) {
        const w = widgetByName(node, name);
        if (!w?.visibility?.suppression || typeof w.hidden !== "boolean") continue;
        const hide = enabled && Object.hasOwn(TARGETS, mode) && mode !== m && !linked(node, name) && !w.connectionSuppressed;
        if (hide && !w.hidden) { w.hidden = true; owned.add(w); }
        else if (!hide && owned.has(w)) { w.hidden = false; owned.delete(w); }
    }
}


app.registerExtension({
    name: "KREAStudio.ResolutionReadout", // legacy extension identity retained
    nodeCreated(node) {
        const kind = NODE_KINDS[node.comfyClass];
        if (!kind || initialized.has(node)) return;
        if (typeof node.addDOMWidget !== "function") {
            console.warn("[Wulfgaard Works] DOM widgets unavailable; use output sockets or full controller summary.");
            return;
        }
        loadStylesheet();
        const panel = element("div", "krea-dashboard");
        Object.assign(panel.style, { width: "100%", height: "100%" });
        const layout = createLayout(node, panel, PANEL_HEIGHT[kind], MIN_WIDTH);
        const widget = node.addDOMWidget("krea_readout", "krea_readout", panel, {
            serialize: false, getMinHeight: layout.minimum, // no maximum: manual resizing stays possible
        });
        widget.serialize = false;
        initialized.add(node);
        let last = null, count = 0, signature = null, baseline = null, failed = false, dismissedError = null;
        let attached = true;
        const hiddenByUs = new Set();
        function showEmpty(title, message, state = "") {
            const prefs = preferences(app);
            layout.render(header(title, state, "RESOLUTION", prefs.mark),
                element("div", "ks-empty", message), prefs.signature);
        }
        function showData(data, preview) {
            const body = kind === "calculator" ? renderCalculator(data) : renderController(data);
            const prefs = preferences(app);
            const heading = header(preview ? "Live estimate · not verified" : "Last backend result · not live", preview ? "preview" : "", "RESOLUTION", prefs.mark);
            if (data.advisories?.length > 1) heading.append(element("div", "ks-warning-count", `${data.advisories.length - 1} warning(s) · see details`));
            if (count > 1) body.append(element("div", "ks-footer", `Showing result ${count} of ${count}; live preview unavailable for mapped results.`));
            body.append(element("div", "ks-footer", preview ? "Uses the last executed source/model; assumes loader contents unchanged. Queue to verify." : "Historical calculation, not measured output. Queue to verify current inputs."));
            layout.render(heading, body, prefs.signature);
        }
        function refresh(force = false) {
            const prefs = preferences(app);
            contextualControls(node, kind, hiddenByUs, prefs.contextual);
            const context = readContext(node, kind), settings = readSettings(node, kind);
            const snapshot = last ? dependencySnapshot(node) : null;
            const historicalOnly = last && (
                count > 1 ||
                !last.loader_context ||
                !settings ||
                !baseline?.complete ||
                !snapshot?.complete
            );
            const nativeError = instrumentError(app, node);
            if (!nativeError) dismissedError = null;
            const error = nativeError?.key === dismissedError ? null : nativeError;
            const next = JSON.stringify([
                context, settings, prefs,
                historicalOnly ? snapshot : null, error
            ]);
            if (!force && signature === next) return;
            signature = next;
            if (error) {
                last = null; baseline = null; failed = true;
                showEmpty("Calculation failed", error.message + " See ComfyUI's error details; queue again after correcting the input.", "invalid");
            } else if (failed) showEmpty("Awaiting successful execution", "Previous calculation failed. Queue again to obtain a new result.", "stale");
            else if (!last) showEmpty("Awaiting execution", "Queue the node to inspect its connected inputs.");
            else if (last.loader_context && !sameContext(context, last.loader_context, kind)) {
                // The final edge limit depends on source dimensions, not the model.
                // If only the model changed, an invalid target can still be flagged
                // conditionally, without showing any old model-derived numbers.
                if (kind === "controller" && settings && context.image &&
                    context.image.id === last.loader_context.image?.id &&
                    context.image.value === last.loader_context.image?.value) {
                    try { planPreview(last, settings, kind); }
                    catch (error) {
                        showEmpty("Invalid target · preview", error.message + " Based on last executed source dimensions; model also awaits verification.", "invalid");
                        node.setDirtyCanvas?.(true, true);
                        return;
                    }
                }
                showEmpty("Inputs changed · stale", "Source or model connection/selection changed. Queue to inspect the actual input objects.", "stale");
            } else if (historicalOnly && baseline !== null &&
                (snapshot.signature !== baseline.signature ||
                snapshot.complete !== baseline.complete)) {
                showEmpty("Dependencies changed · stale", "An observed upstream selection or connection changed. Queue to update; indirect inputs cannot be verified from the browser.", "stale");
            } else if (historicalOnly) {
                // Never assume a linked widget or indirect upstream graph is unchanged.
                showData(last, false);
                layout.appendDetail(element("div", "ks-footer",
                    !baseline?.complete || !snapshot?.complete ?
                        "Live preview unavailable: upstream inspection incomplete. Queue to update." :
                        "Live preview unavailable for these inputs; run the workflow to update."
                ));
            } else if (sameSettings(settings, last.settings)) showData(last, false);
            else if (!prefs.preview) {
                showEmpty("Inputs changed · stale", "Live previews are disabled. Queue to update the calculation.", "stale");
            } else {
                try { showData(planPreview(last, settings, kind), true); }
                catch (error) { showEmpty("Invalid target · preview", error.message + " Python will validate again on execution.", "invalid"); }
            }
            node.setDirtyCanvas?.(true, true);
        }
        showEmpty("Awaiting execution", "Queue the node to inspect its connected inputs.");
        const previous = node.onExecuted;
        node.onExecuted = function (message) {
            previous?.apply(this, arguments);
            if (!attached) return;
            const entries = message?.krea_resolution;
            if (!Array.isArray(entries) || !entries.length) return;
            const data = entries[entries.length - 1];
            last = null; baseline = null; failed = false;
            if (data?.schema_version !== 1 || data.kind !== kind) {
                showEmpty("Unsupported result format", "Check that the Python and JS versions match.", "invalid");
                return;
            }
            try {
                if (!validate(data, kind)) throw Error("Invalid resolution payload");
                last = data; count = entries.length; baseline = dependencySnapshot(node);
                // A fresh successful result supersedes an already displayed error
                // even if the host has not cleared its last-error record yet.
                dismissedError = instrumentError(app, node)?.key ?? null;
                refresh(true);
            } catch (error) {
                last = null;
                showEmpty("Unable to display result", "Use the output sockets or check the browser console.", "invalid");
                console.warn("[Wulfgaard Works] Dashboard error", error);
            }
        };
        // Shared clock, node-local subscription. Skip background graphs; only
        // re-render when the observed state changes. No network requests.
        let unsubscribe = null;
        const observe = () => {
            if (unsubscribe) return;
            unsubscribe = observeInstrument(() => {
                if (instrumentVisible(app, node)) {
                    refresh(); layout.update(preferences(app).sizing);
                }
            });
        };
        observe();
        const added = node.onAdded;
        node.onAdded = function () {
            const result = added?.apply(this, arguments);
            // A host may reattach the same instance (e.g. undo). The display
            // is still ours, but old execution data is not restored.
            if (!unsubscribe) { attached = true; layout.resume(); observe(); refresh(true); }
            return result;
        };
        const removed = node.onRemoved;
        node.onRemoved = function () {
            attached = false;
            unsubscribe?.(); unsubscribe = null;
            layout.dispose();
            last = null; baseline = null; failed = false; dismissedError = null;
            count = 0; signature = null;
            for (const w of hiddenByUs) w.hidden = false;
            hiddenByUs.clear();
            return removed?.apply(this, arguments);
        };
        layout.initialize();
    },
});
