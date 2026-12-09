export const fmt = n => Number(n.toPrecision(6)).toString();
export const mp = n => `${n.toFixed(3)} MP`;
export const dims = (w, h) => `${w} × ${h}`;
export const percent = n => `${Number((n * 100).toPrecision(6))}%`;

