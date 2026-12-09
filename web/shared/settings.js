// Native ComfyUI settings. The host owns persistence; these never enter a prompt.
export const POLICIES = ["Fixed", "Auto-Fit", "Adaptive"];
const PREFIX = "WulfgaardWorks.";
const definitions = [
    { id: PREFIX + "Layout.Sizing", name: "Default dashboard sizing", category: ["Wulfgaard Works", "Layout", "Sizing"], type: "combo", options: POLICIES, defaultValue: "Adaptive", tooltip: "Fixed keeps the node size; Auto-Fit fits the content; Adaptive grows within a limit." },
    ...[
        ["Layout.Emblem", "Show manufacturer's emblem", "Layout"],
        ["Layout.Signature", "Show manufacturer signature", "Layout"],
        ["Behavior.LivePreview", "Enable live calculation previews", "Behavior"],
        ["Behavior.ContextualControls", "Hide inactive parameter controls", "Behavior"],
    ].map(([id, name, section]) => ({ id: PREFIX + id, name, category: ["Wulfgaard Works", section, name], type: "boolean", defaultValue: true })),
];
export function registerPreferences(app) {
    app.registerExtension({ name: "WulfgaardWorks.Settings", settings: definitions });
}
function read(app, id, fallback) {
    try {
        const value = app.extensionManager?.setting?.get?.(PREFIX + id) ??
            app.ui?.settings?.getSettingValue?.(PREFIX + id);
        return value ?? fallback;
    } catch { return fallback; }
}
export function preferences(app) {
    const sizing = read(app, "Layout.Sizing", "Adaptive");
    return {
        sizing: POLICIES.includes(sizing) ? sizing : "Adaptive",
        mark: read(app, "Layout.Emblem", true) !== false,
        signature: read(app, "Layout.Signature", true) !== false,
        preview: read(app, "Behavior.LivePreview", true) !== false,
        contextual: read(app, "Behavior.ContextualControls", true) !== false,
    };
}
