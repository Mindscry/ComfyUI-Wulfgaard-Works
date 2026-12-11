
 // Inspect native graph links without running a node or touching model weights.
 // Only the built-in virtual Reroute is treated as a transparent operation.
function safeInputNode(node, index) {
    try {
        return node.getInputNode?.(index) ?? null;
    } catch {
        return null;
    }
}

export function loaderOrigin(node, index) {
    const seen = new Set([node]);
    let current = node, slot = index;

    for (let depth = 0; depth < 32; depth++) {
        if (current.inputs?.[slot]?.link == null) return null;

        let link;
        try {
            link = current.getInputLink?.(slot);
        } catch {
            return null;
        }

        if (link && link.origin_slot !== 0) return null;

        const upstream = safeInputNode(current, slot);

        if (!upstream || seen.has(upstream) || (upstream.mode ?? 0) !== 0) return null;
        if (current.graph && upstream.graph && current.graph !== upstream.graph) return null;

        seen.add(upstream);

        if (upstream.type !== "Reroute" || upstream.isVirtualNode !== true) return upstream;

        // A virtual reroute must have exactly one input and output.
        if (upstream.inputs?.length !== 1 || upstream.outputs?.length !== 1) return null;

        current = upstream;
        slot = 0;
    }
    return null;
}

// A bounded, best-effort change detector for unsupported dependency paths.
// This is NOT a hash of actual image/model contents or a proof of equivalence.
// No arbitrary widget serialization functions are invoked.
export function dependencySnapshot(node) {
    const visited = new Set();
    let budget = 48, complete = true;

    function walk(current, depth) {
        if (!current || depth > 6 || budget-- <= 0) {
            complete = false;
            return ["unknown"];
        }

        if (visited.has(current)) return ["seen", String(current.id)];

        visited.add(current);

        if ((current.inputs?.length ?? 0) > 32 ||
            (current.widgets?.length ?? 0) > 64) complete = false;

        const values = (current.widgets ?? []).slice(0, 64)
            .filter(w => w.serialize !== false && w.name !== "krea_readout")
            .map(w => [w.name, typeof w.value === "string" ? w.value.slice(0, 512) :
                ["number", "boolean"].includes(typeof w.value) ? w.value : null]);

        const inputs = (current.inputs ?? []).slice(0, 32).map((input, i) =>
            [input.name, input.link ?? null,
                input.link == null ? null : walk(safeInputNode(current, i), depth + 1)]);

        return [String(current.id), current.comfyClass ?? current.type,
            current.mode ?? 0, values, inputs];
    }

    // Exclude the instrument's own widget values; readSettings handles those.
    if ((node.inputs?.length ?? 0) > 32) complete = false;

    const signature = JSON.stringify((node.inputs ?? []).slice(0, 32).map((input, i) =>
        [input.name, input.link ?? null,
            input.link == null ? null : walk(safeInputNode(node, i), 0)]));

    return { signature, complete };
}
