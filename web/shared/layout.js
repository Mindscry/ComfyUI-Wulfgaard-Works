import { element } from "./components.js";
import { POLICIES } from "./settings.js";

// Pure policy function: no DOM or ComfyUI dependencies. All heights in graph units.
export const ADAPTIVE_MAX = 600; // panel height, not the entire node
const MIN_PANEL = 100;
export function requestedHeight(policy, natural, current, cap = ADAPTIVE_MAX) {
    if (!Number.isFinite(natural) || natural <= 0) return null;
    if (policy === "Fixed") return null;
    if (policy === "Adaptive") {
        const wanted = Math.max(MIN_PANEL, Math.min(cap, natural));
        return wanted > current + 2 ? wanted : null; // grow only, never shrink
    }
    return policy === "Auto-Fit" ? Math.max(MIN_PANEL, natural) : null;
}

// Node-local layout controller. Header and maker's signature remain outside the
// scroll region. Measure intrinsic content in CSS pixels (not zoomed bounds).
export function createLayout(node, panel, initialHeight, minWidth) {
    const key = "wulfgaard.layout";
    let minimum = initialHeight, body, head, foot, measurement = null;
    let globalPolicy = "Adaptive", disposed = false;
    const menu = node.getExtraMenuOptions;
    const policy = () => POLICIES.includes(node.properties?.[key]) ? node.properties[key] : globalPolicy;
    function render(heading, content, signature) {
        const previousScroll = content.className === "ks-body" && body?.children[0]?.className === "ks-body" ? body.scrollTop : 0;
        head = heading;
        body = element("div", "ks-scroll");
        body.append(content);
        // Keep wheel scrolling local when the host lets DOM events reach us.
        // Ctrl/Meta-wheel remains available to the canvas/browser for zoom.
        body.addEventListener?.("wheel", event => {
            if (!event.ctrlKey && !event.metaKey && body.scrollHeight > body.clientHeight) event.stopPropagation();
        }, { passive: true });
        foot = signature ? element("div", "ks-maker", "Made by Wulfgaard Works.") : null;
        panel.replaceChildren(head, body, ...(foot ? [foot] : []));
        body.scrollTop = previousScroll || 0;
    }
    function measure() {
        if (!body || !panel.clientWidth || !panel.clientHeight || !body.clientHeight || !body.children[0]) return null;
        const content = body.children[0].offsetHeight;
        if (!Number.isFinite(content) || content <= 0) return null;
        // Current non-scroll region includes padding, borders, header and footer.
        // 12px allowance empirically validated on GHOST II (Matt, v0.6).
        return Math.ceil(panel.clientHeight - body.clientHeight + content + 12);
    }
    function fit(wanted, growOnly = false) {
        if (!Number.isFinite(wanted) || !node.size || !node.computeSize || !node.setSize) return;
        if (node.flags?.collapsed || node.flags?.pinned) return;
        // Ask the host to account for sockets, widgets and their margins. Avoid
        // permanently raising the minimum so a later manual resize is possible.
        minimum = wanted;
        try {
            const [, h] = node.computeSize();
            const next = growOnly ? Math.max(node.size[1], h) : h;
            if (Number.isFinite(next) && Math.abs(next - node.size[1]) > 2) {
                node.setSize([node.size[0], next]);
                node.setDirtyCanvas?.(true, true);
            }
        } finally { minimum = MIN_PANEL; }
    }
    function update(defaultPolicy) {
        if (disposed) return;
        globalPolicy = defaultPolicy;
        const active = policy();
        const natural = measure();
        if (natural == null || node.flags?.collapsed || node.flags?.pinned) return;
        // No repeated forcing on a manual vertical resize. Re-evaluate only on
        // meaningful content/width/policy changes. Ignore minor rounding noise.
        const next = `${active}:${Math.round(panel.clientWidth / 2)}:${Math.round(natural / 2)}`;
        if (next === measurement) return;
        const first = measurement === null;
        measurement = next;
        // Do not shrink a saved node on first display. If its content is
        // already larger, grow under the selected policy to avoid clipping.
        if (first && natural <= panel.clientHeight + 2) return;
        const height = requestedHeight(active, natural, panel.clientHeight);
        if (height !== null) fit(height, first || active === "Adaptive");
    }
    function fitNow() { const natural = measure(); if (natural !== null) fit(Math.max(MIN_PANEL, natural)); }
    function choose(value) {
        node.properties ??= {};
        // Keep the property workflow-local; never serialize dashboard results.
        if (typeof node.setProperty === "function") node.setProperty(key, value);
        else node.properties[key] = value;
        measurement = "changed";
        update(globalPolicy);
        node.setDirtyCanvas?.(true, true);
    }
    node.getExtraMenuOptions = function (canvas, options) {
        const result = menu?.apply(this, arguments);
        if (Array.isArray(options)) {
            options.push(null, { content: "Wulfgaard Works layout", has_submenu: true, submenu: { options: [
                ...["Global", ...POLICIES].map(value => ({ content: `${(node.properties?.[key] ?? "Global") === value ? "✓ " : ""}${value === "Global" ? "Use global preference" : value}`, callback: () => choose(value) })),
                { content: "Fit to content now", callback: fitNow },
            ] } });
        }
        return result;
    };
    return {
        minimum: () => minimum,
        render,
        appendDetail(el) { body?.children[0]?.append(el); },
        update,
        initialize() {
            try {
                if (node.computeSize && node.setSize && node.size) {
                    const [w, h] = node.computeSize();
                    node.setSize([Math.max(node.size[0], w, minWidth), Math.max(node.size[1], h)]);
                }
            } finally { minimum = MIN_PANEL; }
        },
        dispose() { disposed = true; },
        resume() { disposed = false; measurement = null; },
    };
}
