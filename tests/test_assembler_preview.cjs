// Exercise the extension's lifecycle and payload handling with test doubles.
// This is not a browser, a ComfyUI server, or a CSS layout test.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
class Element {
    constructor(tag) { this.tag = tag; this.style = {}; this.children = []; this.attributes = {}; this.textContent = ''; this.value = ''; }
    append(...children) { this.children.push(...children); }
    setAttribute(key, value) { this.attributes[key] = value; }
    set innerHTML(value) { throw Error('Preview must not use HTML'); }
}
let extension;
const app = { registerExtension(value) { extension = value; } };
const document = { createElement: tag => new Element(tag) };
const source = fs.readFileSync(path.join(__dirname, '../web/assembler_preview.js'), 'utf8').replace(/^import .*;\r?\n/gm, '');
vm.runInNewContext(source, {app, document});
function makeNode(comfyClass = 'WulfgaardAssembler') {
    return { comfyClass, widgets: [], size: [200, 200], calls: 0,
        addDOMWidget(name, type, panel, options) { const w = { name, type, panel, options }; this.widgets.push(w); return w; },
        onExecuted() { this.calls++; return 'original'; },
        computeSize() { return [300, 350]; }, setSize(size) { this.size = size; } };
}
let count = 0;
function check(name, fn) { fn(); count++; console.log('PASS ' + name); }
const payload = {schema_version: 1, composition_seed: '42', library: 'BLACK FOX', selection_count: 1, prompt: '<script>bad()</script>', breakdown: 'one choice'};
check('unrelated nodes untouched', () => {const node = makeNode('Other'); extension.nodeCreated(node); assert.equal(node.widgets.length, 0);});
check('older frontend fallback', () => {const node = makeNode(); delete node.addDOMWidget; extension.nodeCreated(node); assert.equal(node.widgets.length, 0);});
const node = makeNode();
check('initialization is idempotent and nonserialized', () => {extension.nodeCreated(node); extension.nodeCreated(node); assert.equal(node.widgets.length, 1); assert.equal(node.widgets[0].serialize, false); assert.equal(node.widgets[0].options.serialize, false); assert.equal(node.size[0], 340); assert.equal(node.size[1], 420);});
const [title, status, promptLabel, prompt, breakdownLabel, breakdown] = node.widgets[0].panel.children;
check('initial state and read-only controls', () => {assert.match(title.textContent, /Last successful execution/); assert.match(status.textContent, /Awaiting execution/); assert.equal(promptLabel.textContent, "Resolved prompt"); assert.equal(breakdownLabel.textContent, "Selection breakdown"); assert.equal(prompt.readOnly, true); assert.equal(breakdown.readOnly, true);});
check('execution retains original handler and renders plain text', () => {assert.equal(node.onExecuted({wulfgaard_assembler:[payload]}), 'original'); assert.equal(node.calls, 1); assert.equal(prompt.value, payload.prompt); assert.equal(breakdown.value, payload.breakdown); assert.match(status.textContent, /Seed 42/); assert.match(status.textContent, /Not live/);});
check('batch shows last result', () => {node.onExecuted({wulfgaard_assembler:[payload, {...payload, prompt:'last'}]}); assert.equal(prompt.value, 'last'); assert.match(status.textContent, /Showing 2 of 2/);});
check('unknown schema is rejected', () => {node.onExecuted({wulfgaard_assembler:[{...payload,schema_version:2}]}); assert.match(status.textContent, /No compatible/); assert.equal(prompt.value, ''); assert.equal(breakdown.value, '');});
check('malformed payload rejected', () => {node.onExecuted({wulfgaard_assembler:[{...payload,selection_count:-1}]}); assert.match(status.textContent, /No compatible/);});
check('missing payload rejected', () => {node.onExecuted({}); assert.match(status.textContent, /No compatible/);});
check('separate nodes have independent preview state', () => {const other = makeNode(); extension.nodeCreated(other); node.onExecuted({wulfgaard_assembler:[payload]}); assert.match(other.widgets[0].panel.children[1].textContent, /Awaiting execution/);});
check('preview uses host width and bounded text fields', () => {const w = node.widgets[0]; assert.equal(w.panel.style.width, '100%'); assert.equal(w.panel.style.minWidth, '0'); assert.equal(w.panel.style.maxWidth, '100%'); assert.equal(w.panel.style.overflowWrap, 'anywhere'); assert.equal(prompt.style.maxWidth, '100%'); assert.equal(breakdown.style.minWidth, '0'); assert.equal(w.options.getMinHeight(), 240);});
console.log(`${count} ASSEMBLER preview tests passed.`);
