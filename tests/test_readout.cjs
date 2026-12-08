// Run with Node.js, not inside ComfyUI. Minimal browser/app test doubles.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
let extension;
const app = { registerExtension(value) { extension = value; } };
const document = { createElement() { return { style: {}, children: [], append(...children) { this.children.push(...children); } }; } };
const source = fs.readFileSync(path.join(__dirname, '../web/resolution_readout.js'), 'utf8');
vm.runInNewContext(source.replace(/^import .*;\r?\n/, ''), { app, document, console });
function makeNode(comfyClass) {
    return { comfyClass, size: [200, 200], calls: 0, widgets: [],
        onExecuted() { this.calls++; },
        addDOMWidget(name, type, panel, options) { const widget = { name, panel, options }; this.widgets.push(widget); return widget; },
        computeSize() { return [340, 500]; }, setSize(size) { this.size = size; }
    };
}
const other = makeNode('OtherNode'); extension.nodeCreated(other); assert.equal(other.widgets.length, 0);
const calc = makeNode('KREAStudioUpscaleCalculator'); extension.nodeCreated(calc); extension.nodeCreated(calc);
assert.equal(calc.widgets.length, 1); const cw = calc.widgets[0];
assert.equal(cw.serialize, false); assert.equal(cw.options.serialize, false);
assert.equal(cw.panel.children[0].textContent, 'Awaiting execution');
const payload = {schema_version:1,kind:'calculator',native_scale:4,desired_scale:1.5,resize_factor:0.375,pixel_multiplier:2.25};
calc.onExecuted({krea_resolution:[payload]});
assert.match(cw.panel.children[1].textContent, /Resize factor: 0.375/); assert.equal(calc.calls,1);
assert.equal(cw.panel.children[0].textContent, 'Last backend result — not live');
const fresh = makeNode('KREAStudioUpscaleCalculator'); extension.nodeCreated(fresh); assert.equal(fresh.widgets[0].panel.children[0].textContent,'Awaiting execution');
calc.onExecuted({krea_resolution:[{...payload,schema_version:2}]}); assert.equal(cw.panel.children[0].textContent,'Unsupported result format');
const controller = makeNode('KREAStudioResolutionController'); extension.nodeCreated(controller);
controller.onExecuted({krea_resolution:[{schema_version:1,kind:'controller',native_scale:4,resize_factor:1.875,source_width:512,source_height:512,source_megapixels:0.262144,aspect_ratio:'1:1',batch_size:1,resolution_mode:'Long Edge',intermediate_width:2048,intermediate_height:2048,intermediate_megapixels:4.194304,intermediate_buffer_gb:0.050331648,target_width:3840,target_height:3840,output_megapixels:14.7456,advisories:['Additional conventional resizing required.']}]});
assert.match(controller.widgets[0].panel.children[1].textContent,/Target: 3840 × 3840 \(14.746 MP\)/);
assert.match(controller.widgets[0].panel.children[1].textContent,/not peak memory/);
console.log('JS mock tests passed');
