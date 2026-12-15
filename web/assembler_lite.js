import { app } from "../../scripts/app.js";

// Keep native widget identities, types, values and serialization intact.
// The full ASSEMBLER extension and engine are deliberately untouched.
const initialized = new WeakSet();

function composePayload(payload) {
    return payload?.schema_version === 1 && payload.mode === "compose" &&
        typeof payload.composition_seed === "string" &&
        typeof payload.library === "string" &&
        Number.isSafeInteger(payload.selection_count) && payload.selection_count >= 0 &&
        typeof payload.prompt === "string" && typeof payload.breakdown === "string";
}

function createText(tag, text) {
    const el = document.createElement(tag);
    el.textContent = text;
    return el;
}

app.registerExtension({
    name: "WulfgaardWorks.AssemblerLite",
    nodeCreated(node) {
        if (node.comfyClass !== "WulfgaardAssemblerLite" || initialized.has(node)) return;
        const find = name => node.widgets?.find(w => w.name === name);
        const mode = find("enable_wildcard_mode");
        const seed = find("composition_seed");
        const library = find("library");
        const manual = find("manual_selections");
        const template = find("template");
        if (!mode || !seed || !library || !manual || !template) return;
        initialized.add(node);

        const enabled = () => mode.value === true;
        const modeLinked = () => (node.inputs ?? []).some(input =>
            (input.name === mode.name || input.widget?.name === mode.name) && input.link != null);
        // A linked mode is unknown until execution. Keep its controls available.
        const showComposition = () => enabled() || modeLinked();
        const controls = [...new Set([...(seed.linkedWidgets ?? []),
            ...[find("control_after_generate"), find("control_before_generate")].filter(Boolean)])];
        // Leave the native seed policy/value intact. Suppress its native queue
        // callbacks while direct mode is locally selected, not by rewriting it
        // to fixed (which would lose the user's preferred policy).
        for (const w of new Set([seed, ...controls])) {
            for (const key of ["beforeQueued", "afterQueued"]) {
                const original = w[key];
                if (typeof original === "function") {
                    w[key] = function () {
                        if (showComposition()) return original.apply(this, arguments);
                    };
                }
            }
        }

        // Modern ComfyUI supports hidden without removing widgets from the
        // serialization order. On older hosts, fail open (visible controls)
        // instead of mutating widget types or risking lost workflow values.
        const canHide = [seed, library, manual, ...controls].every(w => "hidden" in w);
        if (!canHide) return;

        let manualOpen = false;
        let previewOpen = false;
        let lastCompose = null;
        let manualButton, previewButton, previewWidget, status, prompt, breakdown;
        const disclosureSupported = typeof node.addWidget === "function" && typeof node.addDOMWidget === "function";
        if (disclosureSupported) {
            manualButton = node.addWidget("button", "assembler_manual_toggle", null, () => {
                manualOpen = !manualOpen;
                sync(true);
            }, { serialize: false });
            previewButton = node.addWidget("button", "assembler_preview_toggle", null, () => {
                previewOpen = !previewOpen;
                sync(true);
            }, { serialize: false });
            for (const w of [manualButton, previewButton]) w.serialize = false;
            const panel = document.createElement("div");
            Object.assign(panel.style, {display: "flex", flexDirection: "column", gap: "5px",
                padding: "8px", boxSizing: "border-box", width: "100%", minWidth: "0", maxWidth: "100%", height: "100%", minHeight: "0", overflowWrap: "anywhere", overflow: "auto",
                color: "var(--input-text, #e8e2d5)", background: "var(--comfy-menu-bg, #27292b)",
                border: "1px solid #b49a6c55", borderRadius: "5px"});
            status = createText("div", "Awaiting composition. Queue the node.");
            status.style.color = "#b49a6c";
            prompt = document.createElement("textarea");
            breakdown = document.createElement("textarea");
            for (const [field, label] of [[prompt, "Resolved prompt"], [breakdown, "Selection breakdown"]]) {
                field.readOnly = true;
                field.setAttribute("aria-label", label);
                field.placeholder = label;
                Object.assign(field.style, {width: "100%", minWidth: "0", maxWidth: "100%", minHeight: "50px", flex: "1 1 0",
                    boxSizing: "border-box", resize: "none", color: "inherit",
                    background: "var(--comfy-input-bg, #1c1e20)"});
            }
            panel.append(status, createText("div", "Resolved prompt"), prompt,
                createText("div", "Selection breakdown"), breakdown);
            previewWidget = node.addDOMWidget("assembler_lite_preview", "wulfgaard_assembler_lite_preview",
                panel, {serialize: false, hideOnZoom: true, getMinHeight: () => 240, getHeight: () => "100%"});
            previewWidget.serialize = false;
        }

        let lastBudget;
        function sync(resize) {
            const show = showComposition();
            // Hide only our widgets, not any connected input slots. Linked
            // values still serialize and resolve through the native graph.
            for (const w of [seed, library, ...controls]) w.hidden = !show;
            manual.hidden = !(show && (manualOpen || !disclosureSupported));
            if (manualButton) {
                manualButton.hidden = !show;
                manualButton.label = manualOpen ? "Hide manual selections" : "Show manual selections";
                previewButton.hidden = !show;
                previewButton.label = previewOpen ? "Hide last composition" : "Show last composition";
                previewWidget.hidden = !(show && previewOpen);
                // Explicit DOM visibility is a redundant guard for canvas hosts.
                if (previewWidget.element) previewWidget.element.style.display = previewWidget.hidden ? "none" : "flex";
                const payload = lastCompose;
                status.textContent = payload ? `Last successful composition | Seed ${payload.composition_seed} | ${payload.selection_count} selections | Not live` : "Awaiting composition. Queue the node.";
                prompt.value = payload?.prompt ?? "";
                breakdown.value = payload?.breakdown ?? "";
            }
            // Add/subtract a layout allowance instead of stealing editor space.
            // The host's computeSize is still the minimum authority. This is
            // deliberately local geometry, not a global renderer monkeypatch.
            const budget = show ? 24 * (2 + controls.length + (disclosureSupported ? 2 : 0)) +
                ((!manual.hidden) ? 120 : 0) + ((previewWidget && !previewWidget.hidden) ? 250 : 0) : 0;
            if (resize && typeof node.setSize === "function" && typeof node.computeSize === "function") {
                const size = node.size ?? [340, 260];
                const minimum = node.computeSize();
                const delta = lastBudget === undefined ? 0 : budget - lastBudget;
                node.setSize([Math.max(size[0], minimum[0], 300),
                    Math.max(size[1] + delta, minimum[1], 220 + budget)]);
            }
            lastBudget = budget;
            node.setDirtyCanvas?.(true, true);
        }

        const callback = mode.callback;
        mode.callback = function () {
            const result = callback?.apply(this, arguments);
            sync(true);
            return result;
        };
        const configure = node.onConfigure;
        node.onConfigure = function () {
            const result = configure?.apply(this, arguments);
            // Saved size is authoritative: do not add a second expansion on load.
            manualOpen = false;
            previewOpen = false;
            lastCompose = null;
            sync(false);
            return result;
        };
        const connections = node.onConnectionsChange;
        node.onConnectionsChange = function () {
            const result = connections?.apply(this, arguments);
            sync(true);
            return result;
        };
        const executed = node.onExecuted;
        node.onExecuted = function (message) {
            const result = executed?.apply(this, arguments);
            const values = message?.wulfgaard_assembler_lite;
            const payload = Array.isArray(values) ? values[values.length - 1] : undefined;
            // Successful direct runs clear old composition data; failed runs
            // don't masquerade as a new successful result.
            lastCompose = composePayload(payload) ? payload : null;
            sync(false);
            return result;
        };
        sync(true);
    },
});
