// Inspect native graph links without running a node or touching model weights.
// Only the built-in virtual Reroute is treated as a transparent operation.
export function loaderOrigin(node, index) {
    const seen = new Set([node]);
    let current = node, slot = index;
    for (let depth = 0; depth < 32; depth++) {
        if (current.inputs?.[slot]?.link == null) return null;
        const link = current.getInputLink?.(slot);
        if (link && link.origin_slot !== 0) return null;
        const upstream = current.getInputNode?.(slot);
        if (!upstream || seen.has(upstream) || (upstream.mode ?? 0) !== 0) return null;
        if (current.graph && upstream.graph && current.graph !== upstream.graph) return null;
        seen.add(upstream);
        if (upstream.type !== "Reroute" || upstream.isVirtualNode !== true) return upstream;
        // A virtual reroute must have exactly one input and output.
        if (upstream.inputs?.length !== 1 || upstream.outputs?.length !== 1) return null;
        current = upstream; slot = 0;
    }
    return null;
}
// A bounded, best-effort change detector for unsupported dependency paths.
// This is NOT a hash of actual image/model contents or a proof of equivalence.
// No arbitrary widget serialization functions are invoked.
export function dependencySnapshot(node) {
    const visited = new Set();
    let budget = 48;
    function walk(current, depth) {
        if (!current || depth > 6 || budget-- <= 0) return ["unknown"];
        if (visited.has(current)) return ["seen", String(current.id)];
        visited.add(current);
        const values = (current.widgets ?? []).slice(0, 64).filter(w => w.serialize !== false && w.name !== "krea_readout")
            .map(w => [w.name, typeof w.value === "string" ? w.value.slice(0, 512) :
                ["number", "boolean"].includes(typeof w.value) ? w.value : null]);
        const inputs = (current.inputs ?? []).slice(0, 32).map((input, i) =>
            [input.name, input.link ?? null, input.link == null ? null : walk(current.getInputNode?.(i), depth + 1)]);
        return [String(current.id), current.comfyClass ?? current.type, current.mode ?? 0, values, inputs];
    }
    // Exclude the instrument's own widget values; readSettings handles those.
    return JSON.stringify((node.inputs ?? []).slice(0, 32).map((input, i) =>
        [input.name, input.link ?? null, input.link == null ? null : walk(node.getInputNode?.(i), 0)]));
}
