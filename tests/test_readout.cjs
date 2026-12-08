// Node.js test doubles: exercise extension lifecycle, not ComfyUI or CSS layout.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
class Element {
    constructor(tag) { this.tag = tag; this.style = {}; this.children = []; this.attributes = {}; this.text = ''; }
    append(...children) { this.children.push(...children); }
    replaceChildren(...children) { this.children = children; this.text = ''; }
    setAttribute(k,v) { this.attributes[k] = v; }
    set textContent(value) { this.text = String(value); this.children = []; }
    get textContent() { return this.text + this.children.map(c => c.textContent).join(' '); }
}
const head = new Element('head');
const document = {head, createElement: t => new Element(t), createElementNS: (_,t) => new Element(t),
    getElementById: id => head.children.find(e => e.id === id)};
let extension;
const app = {registerExtension(value) {extension=value;}};
const source = fs.readFileSync(path.join(__dirname,'../web/resolution_readout.js'),'utf8');
vm.runInNewContext(source.replace(/^import .*;\r?\n/,'').replaceAll('import.meta.url','"http://localhost/extensions/KREA/resolution_readout.js"'), {app,document,console:{warn(){}},URL});
function makeNode(comfyClass) {
    return {comfyClass,size:[200,200],calls:0,widgets:[],onExecuted(){this.calls++;},
        addDOMWidget(name,type,panel,options){const widget={name,panel,options};this.widgets.push(widget);return widget;},
        computeSize(){return [340,500];},setSize(size){this.size=size;}};
}
function descendants(e,tag){return [ ...(e.tag===tag?[e]:[]), ...e.children.flatMap(c=>descendants(c,tag)) ];}
const other=makeNode('Other'); extension.nodeCreated(other); assert.equal(other.widgets.length,0);
const calc=makeNode('KREAStudioUpscaleCalculator'); extension.nodeCreated(calc); extension.nodeCreated(calc);
assert.equal(calc.widgets.length,1); const cw=calc.widgets[0];
assert.equal(cw.serialize,false); assert.equal(cw.options.serialize,false);
assert.match(cw.panel.textContent,/Awaiting execution/);
const payload={schema_version:1,kind:'calculator',native_scale:4,desired_scale:1.5,resize_factor:0.375,pixel_multiplier:2.25};
calc.onExecuted({krea_resolution:[payload]}); assert.equal(calc.calls,1);
assert.match(cw.panel.textContent,/0.375/); assert.match(cw.panel.textContent,/not live/);
const rects=descendants(cw.panel,'rect'); assert.equal(rects.length,3);
assert.equal(Number(rects[1].attributes.width)/Number(rects[0].attributes.width),4);
const fresh=makeNode('KREAStudioUpscaleCalculator'); extension.nodeCreated(fresh);
assert.match(fresh.widgets[0].panel.textContent,/Awaiting execution/); assert.equal(head.children.length,1);
calc.onExecuted({krea_resolution:[{...payload,schema_version:2}]}); assert.match(cw.panel.textContent,/Unsupported result format/);
calc.onExecuted({krea_resolution:[{...payload,resize_factor:NaN}]}); assert.match(cw.panel.textContent,/Unable to display result/);
calc.onExecuted({krea_resolution:[payload,payload]}); assert.match(cw.panel.textContent,/Showing result 2 of 2/);
const controller=makeNode('KREAStudioResolutionController'); extension.nodeCreated(controller);
const data={schema_version:1,kind:'controller',native_scale:4,desired_scale:7.5,resize_factor:1.875,source_width:512,source_height:512,source_megapixels:0.262144,aspect_ratio:'1:1',batch_size:1,resolution_mode:'Long Edge',intermediate_width:2048,intermediate_height:2048,intermediate_megapixels:4.194304,intermediate_buffer_gb:0.050331648,target_width:3840,target_height:3840,output_megapixels:14.7456,advisories:['Additional conventional resizing required.']};
controller.onExecuted({krea_resolution:[data]}); const cp=controller.widgets[0].panel;
assert.match(cp.textContent,/3840 × 3840/); assert.match(cp.textContent,/14.746 MP/); assert.match(cp.textContent,/not peak memory/);
controller.onExecuted({krea_resolution:[{...data,source_width:1024,source_height:512,intermediate_width:4096,intermediate_height:2048,target_width:3840,target_height:1920,advisories:['Downsample the model output.','Intermediate RGB float32 tensor alone is at least 1 GB.']}]});
const r=descendants(cp,'rect'); assert.equal(Number(r[0].attributes.width)/Number(r[0].attributes.height),2);
assert.equal(Number(r[1].attributes.width)/Number(r[0].attributes.width),4);
assert.match(cp.textContent,/Downsample/); assert.ok(descendants(cp,'div').some(e=>e.className==='ks-advisory ks-warning'));
console.log('JS mock tests passed');
