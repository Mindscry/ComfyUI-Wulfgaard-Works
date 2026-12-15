import { app } from "../../scripts/app.js";

// Phase I-D: a read-only instrument display, NOT a second wildcard engine.
// The preview is always the last successful execution, never a live estimate.
const initialized = new WeakSet();

function createText(tag, text) {
    const element = document.createElement(tag);
    element.textContent = text;
    return element;
}

function validPayload(payload) {
    return payload && payload.schema_version === 1 &&
        typeof payload.composition_seed === "string" &&
        typeof payload.library === "string" &&
        Number.isSafeInteger(payload.selection_count) && payload.selection_count >= 0 &&
        typeof payload.prompt === "string" && typeof payload.breakdown === "string";
}

app.registerExtension({
    name: "WulfgaardWorks.AssemblerPreview",
    nodeCreated(node) {
        if (node.comfyClass !== "WulfgaardAssembler" || initialized.has(node)) return;
        if (typeof node.addDOMWidget !== "function") return;
        initialized.add(node);

        const panel = document.createElement("div");
        Object.assign(panel.style, {
            display: "flex", flexDirection: "column", gap: "6px",
            padding: "8px", boxSizing: "border-box", overflow: "auto",
            width: "100%", minWidth: "0", maxWidth: "100%", height: "100%", minHeight: "0", overflowWrap: "anywhere", color: "var(--input-text, #e8e2d5)",
            background: "var(--comfy-menu-bg, #27292b)",
            border: "1px solid #b49a6c55", borderRadius: "5px",
        });
        const title = createText("strong", "ASSEMBLER | Last successful execution");
        title.style.color = "#b49a6c";
        const status = createText("div", "Awaiting execution. Queue the node to compose.");
        const prompt = document.createElement("textarea");
        const breakdown = document.createElement("textarea");
        for (const [field, label] of [[prompt, "Resolved prompt"], [breakdown, "Selection breakdown"]]) {
            field.readOnly = true;
            field.setAttribute("aria-label", label);
            field.placeholder = label;
            Object.assign(field.style, { width: "100%", minWidth: "0", maxWidth: "100%", minHeight: "68px", flex: "1 1 0",
                boxSizing: "border-box", resize: "none", color: "inherit",
                background: "var(--comfy-input-bg, #1c1e20)", border: "1px solid #7775" });
        }
        panel.append(title, status, createText("div", "Resolved prompt"), prompt,
            createText("div", "Selection breakdown"), breakdown);
        const widget = node.addDOMWidget("assembler_preview", "wulfgaard_assembler_preview", panel,
            { serialize: false, hideOnZoom: true, getMinHeight: () => 240, getHeight: () => "100%" });
        widget.serialize = false;
        if (typeof node.setSize === "function" && typeof node.computeSize === "function") {
            const minimum = node.computeSize();
            const current = node.size || [0, 0];
            node.setSize([Math.max(current[0], minimum[0], 340), Math.max(current[1], minimum[1], 420)]);
        }

        const original = node.onExecuted;
        node.onExecuted = function(message) {
            const returned = original?.apply(this, arguments);
            const values = message?.wulfgaard_assembler;
            const payload = Array.isArray(values) ? values[values.length - 1] : undefined;
            if (!validPayload(payload)) {
                status.textContent = "No compatible ASSEMBLER preview in this result.";
                prompt.value = "";
                breakdown.value = "";
                return returned;
            }
            const batch = values.length > 1 ? ` | Showing ${values.length} of ${values.length}` : "";
            status.textContent = `Seed ${payload.composition_seed} | ${payload.selection_count} selections${batch} | Not live`;
            // Text only: prompt/library content is never interpreted as HTML.
            prompt.value = payload.prompt;
            breakdown.value = payload.breakdown;
            return returned;
        };
    },
});
