// A CSS file contains the visual language; JS owns data and DOM structure.
// import.meta.url is the URL of THIS module, not the URL of the ComfyUI page.
export function loadStylesheet() {
    if (document.getElementById("wulfgaard-works-dashboard-css")) return;
    const link = document.createElement("link");
    link.id = "wulfgaard-works-dashboard-css";
    link.rel = "stylesheet";
    link.href = new URL("./wulfgaard_theme.css", import.meta.url).href;
    document.head.append(link);
}

// Small reusable HTML building blocks. textContent treats data as text, not HTML.
export function element(tag, className, text) {
    const el = document.createElement(tag);
    el.className = className;
    if (text !== undefined) el.textContent = String(text);
    return el;
}
export function tile(label, value, detail = "") {
    const el = element("div", "ks-tile");
    el.append(element("div", "ks-label", label), element("div", "ks-value", value));
    if (detail) el.append(element("div", "ks-detail", detail));
    return el;
}
export function grid(...tiles) {
    const el = element("div", "ks-grid");
    el.append(...tiles);
    return el;
}
export function hero(label, value, detail) {
    const el = tile(label, value, detail);
    el.className = "ks-hero";
    return el;
}
export function advisory(text, warning = false) {
    return element("div", warning ? "ks-advisory ks-warning" : "ks-advisory", text);
}
export function header(statusText, state = "", instrument = "RESOLUTION", showMark = true) {
    const el = element("div", "ks-header");
    const brand = element("div", "ks-brand");
    if (showMark) {
        const mark = element("img", "ks-emblem");
        mark.src = new URL("./wolf.png", import.meta.url).href;
        mark.alt = ""; // decorative: the adjacent brand text is accessible
        brand.append(mark);
    }
    brand.append(element("span", "", `WULFGAARD / ${instrument}`));
    el.append(brand, element("div", `ks-status${state ? ` ks-status-${state}` : ""}`, statusText));
    return el;
}
