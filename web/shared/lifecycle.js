// One observation clock for all instruments; never retain a detached node via
// the scheduler on browsers with WeakRef. Explicit removal works everywhere.
const observers = new Set();
let clock = null;
function stopWhenEmpty() {
    if (!observers.size && clock !== null) {
        clearInterval(clock);
        clock = null;
    }
}
export function observeInstrument(callback) {
    const ref = typeof WeakRef === "function" ? new WeakRef(callback) : { deref: () => callback };
    observers.add(ref);
    if (clock === null) clock = setInterval(() => {
        for (const entry of observers) {
            const fn = entry.deref();
            if (!fn) { observers.delete(entry); continue; }
            try { fn(); } catch (error) { console.warn("[Wulfgaard Works] Observation failed", error); }
        }
        stopWhenEmpty();
    }, 250);
    return () => {
        // Keep the callback alive for the lifetime of its node-local disposer.
        void callback;
        observers.delete(ref);
        stopWhenEmpty();
    };
}
// Skip background graphs where the host exposes the currently visible graph.
// Older hosts without graph information retain the v0.6 observation behavior.
export function instrumentVisible(app, node) {
    if (!node.graph) return false;
    const visible = app.canvas?.graph ?? app.graph;
    return !visible || node.graph === visible;
}
// Read only the current workflow's native error state. Do not route global
// websocket messages by local node ID: another workflow can reuse the ID.
export function instrumentError(app, node) {
    try {
        const manager = app.extensionManager;
        const workflow = manager?.workflow?.activeWorkflow;
        if (!workflow?.graph || workflow.graph !== node.graph) return null;
        if (node.graph.getNodeById?.(node.id) !== node) return null;
        const error = manager.lastExecutionError;
        if (!error || error.node_id == null || String(error.node_id) !== String(node.id) ||
            error.node_type !== node.comfyClass) return null;
        const message = typeof error.exception_message === "string" ? error.exception_message.slice(0, 600) : "See ComfyUI's execution error details.";
        return { key: JSON.stringify([error.prompt_id ?? null, error.node_id, error.node_type, message]), message };
    } catch { return null; }
}
