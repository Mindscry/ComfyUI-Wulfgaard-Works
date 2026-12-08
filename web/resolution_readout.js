import { app } from "../../scripts/app.js";

// Registered node types receive our readout.
// Briefly made a mess until I sorted this out.
const NODE_KINDS = {
    KREAStudioUpscaleCalculator: "calculator",
    KREAStudioResolutionController: "controller",
};
const initialized = new WeakSet();

// Formatting only, no resolution math here.
function formatReadout(data) {
    const scale = `${data.native_scale}×`;
    const factor = Number(data.resize_factor.toPrecision(8)).toString();
    if (data.kind === "calculator") {
        return [
            `Native model: ${scale}`,
            `Desired scale: ${data.desired_scale}×`,
            `Resize factor: ${factor}`,
            `Final pixels: approx. ${data.pixel_multiplier}×`,
        ].join("\n");
    }
    return [
        `Source: ${data.source_width} × ${data.source_height}`,
        `${data.source_megapixels.toFixed(3)} MP | ${data.aspect_ratio} | Batch ${data.batch_size}`,
        `Native model: ${scale} | ${data.resolution_mode}`,
        `Intermediate: ${data.intermediate_width} × ${data.intermediate_height}`,
        `${data.intermediate_megapixels.toFixed(3)} MP | ${data.intermediate_buffer_gb.toFixed(3)} GB*`,
        `Target: ${data.target_width} × ${data.target_height} (${data.output_megapixels.toFixed(3)} MP)`,
        `Resize factor: ${factor}`,
        ...data.advisories,
        "*RGB float32, whole batch; not peak memory.",
    ].join("\n");
}

// Registered my readout.
app.registerExtension({
    name: "KREAStudio.ResolutionReadout",

    nodeCreated(node) {
        const kind = NODE_KINDS[node.comfyClass];
        if (!kind || initialized.has(node)) return;
        if (typeof node.addDOMWidget !== "function") {
            console.warn("[KREA Studio] DOM widgets unavailable; use summary socket.");
            return;
        }

        // TIL: DOM = Document Object Model: the browser's live HTML structure.
        // I've put off learning this for two decades; this is going to make my 9-5 easier.
        // Cross-implemented into my org website dev chain.
        const panel = document.createElement("div");
        Object.assign(panel.style, {
            boxSizing: "border-box",
            width: "100%",
            height: "100%",
            overflow: "auto",
            padding: "8px",
            border: "1px solid var(--border-color, #555)",
            borderRadius: "6px",
            background: "var(--comfy-input-bg, #20242b)",
            color: "var(--input-text, #ddd)",
            fontSize: "12px",
        });
        const status = document.createElement("div");
        status.style.fontWeight = "bold";
        const body = document.createElement("pre");
        Object.assign(body.style, {
            whiteSpace: "pre-wrap", overflowWrap: "anywhere",
            margin: "6px 0 0", font: "inherit", lineHeight: "1.45",
        });
        status.textContent = "Awaiting execution";
        body.textContent = "Queue the workflow to inspect the connected inputs.";
        panel.append(status, body);

        // Display-only widget: do not write calculated data into saved
        // workflows or send it back to Python as an input parameter.
        const height = kind === "calculator" ? 130 : 280;
        const widget = node.addDOMWidget("krea_readout", "krea_readout", panel, {
            serialize: false,
            getMinHeight: () => height,
            getMaxHeight: () => height,
        });
        widget.serialize = false;
        initialized.add(node);

        // Preserve any existing callback, rather than replacing its behavior.
        const previous = node.onExecuted;
        node.onExecuted = function (message) {
            previous?.apply(this, arguments);
            const entries = message?.krea_resolution;
            if (!Array.isArray(entries) || !entries.length) return;
            
            // More than one entry can occur with ComfyUI list processing.
            // Display the last entry, not an undocumented aggregate.
            const data = entries[entries.length - 1];
            if (data?.schema_version !== 1 || data.kind !== kind) {
                status.textContent = "Unsupported result format";
                body.textContent = "Check that the Python and JS package versions match.";
                return;
            }
            try {
                const text = formatReadout(data);
                status.textContent = "Last backend result — not live";
                body.textContent = (entries.length > 1 ?
                    `Showing result ${entries.length} of ${entries.length}\n` : "") +
                    text + "\nRun again after changing inputs.";
            } catch (error) {
                status.textContent = "Unable to display result";
                body.textContent = "Use the summary socket or check the browser console.";
                console.warn("[KREA Studio] Readout error", error);
            }
            this.setDirtyCanvas?.(true, true);
        };

        // Request enough room for the display; saved node sizes can override
        // this on workflow load, so the panel also supports scrolling.
        // Investigate resizable window panels? I dunno how to do that yet.
        if (typeof node.computeSize === "function" && typeof node.setSize === "function") {
            const [width, minHeight] = node.computeSize();
            node.setSize([Math.max(node.size[0], width, 340), Math.max(node.size[1], minHeight)]);
        }
    },
});
