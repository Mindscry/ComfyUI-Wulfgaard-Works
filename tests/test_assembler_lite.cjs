// Lifecycle tests with native-widget/DOM doubles, not a real ComfyUI renderer.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
class Element {
    constructor(tag) { this.tag = tag; this.style = {}; this.children = []; this.value = ''; this.textContent = ''; }
    append(...children) { this.children.push(...children); }
    setAttribute() {}
    set innerHTML(value) { throw Error('HTML not allowed'); }
}
let ext;
const app = {registerExtension(e) { ext = e; }};
vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../web/assembler_lite.js'),'utf8').replace(/^import .*;\r?\n/gm,''),
    {app, document: {createElement: tag => new Element(tag)}});
const widget = (name, value, type) => ({name, value, type, hidden: false, options: {}, serialize: true});
function node(comfyClass='WulfgaardAssemblerLite') {
    const mode = widget('enable_wildcard_mode', false, 'toggle');
    const template = widget('template', '{red|blue}', 'customtext');
    const seed = widget('composition_seed',42,'number');
    const control = widget('control_after_generate','randomize','combo');
    seed.linkedWidgets = [control];
    control.beforeQueued = () => {seed.value += 1;};
    control.afterQueued = () => {seed.value += 10;};
    return {comfyClass, widgets:[mode, template, seed, control, widget('library','DEMO','text'),widget('manual_selections','{"1":2}','customtext')],
        size:[450,400], inputs:[], calls:0, configured:0,
        addWidget(type,name,value,callback,options) {const w={...widget(name,value,type),callback,options}; this.widgets.push(w); return w;},
        addDOMWidget(name,type,element,options) {const w={...widget(name,null,type),element,options}; this.widgets.push(w); return w;},
        computeSize() {return [300,200];}, setSize(size) {this.size = size;}, setDirtyCanvas() {},
        onExecuted(){this.calls++;return 'original';},
        onConfigure(){this.configured++;},
    };
}
const find = (n,name) => n.widgets.find(w => w.name === name);
const setMode = (n,value) => {const w = find(n,'enable_wildcard_mode'); w.value = value; w.callback(value);};
const payload = {schema_version:1, mode:'compose', composition_seed:'42', library:'DEMO',selection_count:1,prompt:'<script>test</script>',breakdown:'one choice'};
const message = {wulfgaard_assembler_lite:[payload]};
let count=0;
function test(name, fn) {fn(); count++; console.log('PASS '+name);}
test('full and unrelated nodes untouched', () => {for (const cls of ['WulfgaardAssembler','Other']) {const n=node(cls);ext.nodeCreated(n);assert.equal(n.widgets.length,6); assert.equal(find(n,'library').hidden,false);}});
test('direct mode defaults to prompt and toggle only',()=>{const n=node();ext.nodeCreated(n);assert.deepEqual(n.widgets.filter(w=>!w.hidden).map(w=>w.name),['enable_wildcard_mode','template']);assert.equal(n.size[1],400);});
test('same widgets, values, serialization order and types across transitions',()=>{const n=node(), old=n.widgets.slice();ext.nodeCreated(n);setMode(n,true);assert.equal(find(n,'library').hidden,false);assert.equal(find(n,'composition_seed').hidden,false);assert.equal(find(n,'control_after_generate').hidden,false);assert.equal(find(n,'manual_selections').hidden,true);setMode(n,false);for(let i=0;i<old.length;i++) {assert.equal(n.widgets[i],old[i]);assert.equal(old[i].serialize,true);} assert.equal(find(n,'template').value,'{red|blue}');assert.equal(find(n,'manual_selections').value,'{"1":2}');assert.equal(find(n,'composition_seed').value,42);assert.equal(find(n,'control_after_generate').value,'randomize');});
test('toggle expands and contracts without shrinking the baseline editor',()=>{const n=node();ext.nodeCreated(n);setMode(n,true);assert.ok(n.size[1]>400);const expanded=n.size[1];find(n,'assembler_manual_toggle').callback();assert.ok(n.size[1]>expanded);assert.equal(find(n,'manual_selections').hidden,false);find(n,'assembler_manual_toggle').callback();assert.equal(n.size[1],expanded);setMode(n,false);assert.equal(n.size[1],400);});
test('native seed callbacks suspended off and restored on',()=>{const n=node();ext.nodeCreated(n);const c=find(n,'control_after_generate');c.beforeQueued();c.afterQueued();assert.equal(find(n,'composition_seed').value,42);setMode(n,true);c.beforeQueued();c.afterQueued();assert.equal(find(n,'composition_seed').value,53);setMode(n,false);c.beforeQueued();c.afterQueued();assert.equal(find(n,'composition_seed').value,53);});
test('helper widgets do not serialize, initialization idempotent',()=>{const n=node();ext.nodeCreated(n);ext.nodeCreated(n);assert.equal(n.widgets.length,9);for (const w of n.widgets.slice(6)){assert.equal(w.serialize,false);assert.equal(w.options.serialize,false);}});
test('preview starts collapsed and shows actual last successful execution as plain text',()=>{const n=node();ext.nodeCreated(n);setMode(n,true);const w=find(n,'assembler_lite_preview');assert.equal(w.hidden,true);assert.equal(n.onExecuted(message),'original');assert.equal(n.calls,1);find(n,'assembler_preview_toggle').callback();assert.equal(w.hidden,false);const [status,,prompt,,breakdown]=w.element.children;assert.match(status.textContent,/Seed 42/);assert.match(status.textContent,/Not live/);assert.equal(prompt.value,payload.prompt);assert.equal(prompt.readOnly,true);assert.equal(breakdown.value,payload.breakdown);});
test('direct success clears old composition; malformed payload rejected',()=>{const n=node();ext.nodeCreated(n);setMode(n,true);n.onExecuted(message);const w=find(n,'assembler_lite_preview');setMode(n,false);n.onExecuted({wulfgaard_assembler_lite:[{schema_version:1,mode:'direct'}]});setMode(n,true);assert.equal(w.element.children[2].value,'');n.onExecuted({wulfgaard_assembler_lite:[{...payload,selection_count:-1}]});assert.equal(w.element.children[2].value,'');});
test('configuration restores mode without a second size expansion',()=>{const n=node();ext.nodeCreated(n);find(n,'enable_wildcard_mode').value=true;n.size=[450,560];n.onConfigure({});assert.equal(n.configured,1);assert.equal(n.size[1],560);assert.equal(find(n,'composition_seed').hidden,false);assert.equal(find(n,'manual_selections').hidden,true);find(n,'enable_wildcard_mode').value=false;n.size=[450,400];n.onConfigure({});assert.equal(n.size[1],400);assert.equal(find(n,'composition_seed').hidden,true);});
test('separate instances have independent modes, sizing, previews',()=>{const a=node(),b=node();ext.nodeCreated(a);ext.nodeCreated(b);setMode(a,true);a.onExecuted(message);assert.equal(find(b,'library').hidden,true);assert.equal(find(b,'assembler_lite_preview').element.children[2].value,'');assert.equal(b.size[1],400);});
test('linked mode keeps composition controls available',()=>{const n=node();ext.nodeCreated(n);n.inputs=[{name:'enable_wildcard_mode',link:5}];n.onConnectionsChange();assert.equal(find(n,'library').hidden,false);n.inputs=[];n.onConnectionsChange();assert.equal(find(n,'library').hidden,true);});
test('older host without hidden support leaves native fields intact',()=>{const n=node();delete find(n,'composition_seed').hidden;ext.nodeCreated(n);assert.equal(n.widgets.length,6);assert.equal(find(n,'library').hidden,false);assert.equal(find(n,'composition_seed').type,'number');});
test('host without DOM widgets still exposes composition controls when enabled',()=>{const n=node();delete n.addDOMWidget;ext.nodeCreated(n);assert.equal(find(n,'manual_selections').hidden,true);setMode(n,true);assert.equal(find(n,'manual_selections').hidden,false);assert.equal(n.widgets.length,6);});
test('batch preview uses final payload',()=>{const n=node();ext.nodeCreated(n);n.onExecuted({wulfgaard_assembler_lite:[payload,{...payload,prompt:'last'}]});assert.equal(find(n,'assembler_lite_preview').element.children[2].value,'last');});
test('revealed preview retains flex layout and bounded width',()=>{const n=node();ext.nodeCreated(n);setMode(n,true);find(n,'assembler_preview_toggle').callback();const w=find(n,'assembler_lite_preview');assert.equal(w.element.style.display,'flex');assert.equal(w.element.style.width,'100%');assert.equal(w.element.style.minWidth,'0');assert.equal(w.element.style.maxWidth,'100%');assert.equal(w.element.children[2].style.maxWidth,'100%');assert.equal(w.options.getMinHeight(),240);find(n,'assembler_preview_toggle').callback();assert.equal(w.element.style.display,'none');});
console.log(`${count} ASSEMBLER Lite frontend tests passed.`);
