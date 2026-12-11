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
const timers=new Map(); let timerId=0;
const tick=()=>{for(const fn of timers.values()) fn();};
const settings = new Map(); let settingsExtension;
const app = {registerExtension(value) {if(value.settings) settingsExtension=value; else extension=value;}, extensionManager:{setting:{get:id=>settings.get(id)}}};
const files=['shared/components.js','shared/formatting.js','shared/settings.js','shared/layout.js','shared/lifecycle.js','shared/dependencies.js','resolution_readout.js'];
const source = files.map(f=>fs.readFileSync(path.join(__dirname,'../web',f),'utf8')
    .replace(/^import .*;\r?\n/gm,'').replace(/^export /gm,'')
    .replaceAll('import.meta.url',JSON.stringify('http://localhost/extensions/WW/'+f))).join('\n');
const ctx={app,document,console:{warn(){}},URL,setInterval(fn){timers.set(++timerId,fn);return timerId;},clearInterval(id){timers.delete(id);}};
vm.runInNewContext(source,ctx);
assert.equal(settingsExtension.settings.length,5);
function makeNode(comfyClass) {
    return {comfyClass,size:[200,200],calls:0,widgets:[],graph:{},onExecuted(){this.calls++;},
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
// Live preview from submitted loader context, not guessed model names.
const loader={comfyClass:'UpscaleModelLoader',id:1,mode:0,widgets:[{name:'model_name',value:'Remacri'}]};
const image={comfyClass:'LoadImage',id:2,mode:0,widgets:[{name:'image',value:'wide.png'}]};
const live=makeNode('KREAStudioResolutionController');
const nativeWidget=(name,value)=>({name,value,hidden:false,visibility:{suppression:{}}});
live.widgets=[nativeWidget('resolution_mode','Scale'),nativeWidget('target_scale',1),nativeWidget('target_megapixels',4),nativeWidget('target_long_edge',3840)];
live.inputs=[{name:'upscale_model',link:1},{name:'image',link:2}];
live.getInputNode=i=>[loader,image][i];
live.color='#f00';live.bgcolor='#333';live.title='My custom title';
extension.nodeCreated(live);const lp=live.widgets.at(-1).panel;
const context={upscale_model:{id:'1',value:'Remacri'},image:{id:'2',value:'wide.png'}};
const wide={...data,loader_context:context,settings:{resolution_mode:'Scale',target_scale:1,target_megapixels:4,target_long_edge:3840},source_width:5442,source_height:1530,source_megapixels:8.32626,aspect_ratio:'907:255',intermediate_width:21768,intermediate_height:6120,intermediate_megapixels:133.22016,intermediate_buffer_gb:1.59864192,target_width:5442,target_height:1530,output_megapixels:8.32626,resolution_mode:'Scale',desired_scale:1,resize_factor:.25,advisories:['Downsample the model output.','Intermediate RGB float32 tensor alone is at least 1 GB.']};
live.onExecuted({krea_resolution:[wide]});assert.match(lp.textContent,/Last backend result/);assert.equal(live.widgets[2].hidden,true);assert.equal(live.widgets[1].hidden,false);
live.widgets[1].value=.25;tick();assert.match(lp.textContent,/Live estimate/);assert.match(lp.textContent,/1360 × 382/);assert.match(lp.textContent,/0.0625/);
live.widgets[0].value='Megapixels';tick();assert.match(lp.textContent,/3772 × 1060/);assert.equal(live.widgets[1].hidden,true);assert.equal(live.widgets[2].hidden,false);
live.widgets[0].value='Long Edge';tick();assert.match(lp.textContent,/3840 × 1080/);
live.widgets[0].value='Scale';live.widgets[1].value=4;tick();assert.match(lp.textContent,/Invalid target/);assert.match(lp.textContent,/21768 × 6120/);assert.doesNotMatch(lp.textContent,/Last backend result/);
loader.widgets[0].value='RealESRGAN';tick();assert.match(lp.textContent,/Invalid target/);live.widgets[1].value=1;tick();assert.match(lp.textContent,/Inputs changed/);assert.doesNotMatch(lp.textContent,/1.599 GB/);
loader.widgets[0].value='Remacri';tick();assert.match(lp.textContent,/Last backend result/);
image.widgets[0].value='new.png';tick();assert.match(lp.textContent,/Inputs changed/);image.widgets[0].value='wide.png';tick();
live.inputs.push({name:'target_scale',link:3});tick();assert.match(lp.textContent,/Dependencies changed/);assert.equal(live.widgets[1].hidden,false);
live.inputs.pop();live.widgets[1].value=2;tick();assert.match(lp.textContent,/10884 × 3060/);
assert.equal(live.color,'#f00');assert.equal(live.bgcolor,'#333');assert.equal(live.title,'My custom title');
const before=timers.size;live.onRemoved();assert.equal(timers.size,before);assert.equal(live.widgets[2].hidden,false);
// Calculator live preview independently.
const lc=makeNode('KREAStudioUpscaleCalculator');lc.inputs=[{name:'upscale_model',link:1}];lc.getInputNode=()=>loader;lc.widgets=[nativeWidget('desired_scale','1.5×')];extension.nodeCreated(lc);
lc.onExecuted({krea_resolution:[{...payload,loader_context:{upscale_model:context.upscale_model},settings:{desired_scale:'1.5×'}}]});lc.widgets[0].value='2×';tick();assert.match(lc.widgets[1].panel.textContent,/Live estimate/);assert.match(lc.widgets[1].panel.textContent,/0.5/);
// Simple uses the same dashboard and settings.
const simple=makeNode('WulfgaardResolutionControllerSimple');extension.nodeCreated(simple);simple.onExecuted({krea_resolution:[data]});assert.match(simple.widgets[0].panel.textContent,/3840 × 3840/);
settings.set('WulfgaardWorks.Layout.Signature',false);tick();assert.doesNotMatch(simple.widgets[0].panel.textContent,/Made by Wulfgaard/);
settings.set('WulfgaardWorks.Layout.Emblem',false);tick();assert.equal(descendants(simple.widgets[0].panel,'img').length,0);
settings.set('WulfgaardWorks.Behavior.LivePreview',false);tick();assert.match(lc.widgets[1].panel.textContent,/Live previews are disabled/);
settings.set('WulfgaardWorks.Behavior.ContextualControls',false);tick();
assert.equal(vm.runInNewContext('requestedHeight("Fixed", 500, 200)',ctx),null);
assert.equal(vm.runInNewContext('requestedHeight("Adaptive", 800, 200)',ctx),600);
assert.equal(vm.runInNewContext('requestedHeight("Adaptive", 300, 500)',ctx),null);
assert.equal(vm.runInNewContext('requestedHeight("Auto-Fit", 300, 500)',ctx),300);
const options=[];simple.getExtraMenuOptions(null,options);assert.equal(options[1].content,'Wulfgaard Works layout');options[1].submenu.options[1].callback();assert.equal(simple.properties['wulfgaard.layout'],'Fixed');
console.log('JS mock tests passed (including live preview, stale state, ties-to-even, visibility, cleanup and color preservation)');
// v0.7: one shared clock, transparent built-in reroute, conservative unknowns. Fairly proud of this one.
assert.equal(timers.size,1);
settings.clear();
const routed=makeNode('KREAStudioUpscaleCalculator'); routed.id=30;
const rr={type:'Reroute',isVirtualNode:true,id:31,mode:0,inputs:[{link:2}],outputs:[{}],getInputNode:()=>loader};
routed.inputs=[{name:'upscale_model',link:1}];routed.widgets=[nativeWidget('desired_scale','1.5×')];routed.getInputNode=()=>rr;
extension.nodeCreated(routed);const rp=routed.widgets.at(-1).panel;
routed.onExecuted({krea_resolution:[{...payload,loader_context:{upscale_model:context.upscale_model},settings:{desired_scale:'1.5×'}}]});
routed.widgets[0].value='2×';tick();assert.match(rp.textContent,/Live estimate/);
rr.getInputNode=()=>rr;tick();assert.match(rp.textContent,/Inputs changed/); // cycle bounded
rr.getInputNode=()=>loader;tick();assert.match(rp.textContent,/Live estimate/);
rr.mode=4;tick();assert.match(rp.textContent,/Inputs changed/);rr.mode=0;
// Unknown processing never becomes a live estimate, but observable edits invalidate its history.
const unknown=makeNode('KREAStudioResolutionController');unknown.id=40;const up={id:41,comfyClass:'SomeImageProcessor',widgets:[{name:'width',value:512}],inputs:[]};
unknown.inputs=[{name:'image',link:5}];unknown.getInputNode=()=>up;extension.nodeCreated(unknown);const un=unknown.widgets.at(-1).panel;
unknown.onExecuted({krea_resolution:[data]});assert.match(un.textContent,/Live preview unavailable/);up.widgets[0].value=1024;tick();assert.match(un.textContent,/Dependencies changed/);
// Current workflow + exact node instance + exact type: same local IDs in other tabs are not errors.
const sameId=makeNode('KREAStudioUpscaleCalculator');sameId.id=30;extension.nodeCreated(sameId);sameId.onExecuted({krea_resolution:[payload]});const sp=sameId.widgets.at(-1).panel;
routed.graph.getNodeById=id=>String(id)==='30'?routed:null;
app.extensionManager.workflow={activeWorkflow:{graph:routed.graph}};app.canvas={graph:routed.graph};
app.extensionManager.lastExecutionError={prompt_id:'p1',node_id:'30',node_type:routed.comfyClass,exception_message:'KREA: test failure'};tick();
assert.match(rp.textContent,/Calculation failed/);assert.doesNotMatch(rp.textContent,/Live estimate/);assert.doesNotMatch(sp.textContent,/Calculation failed/);
app.extensionManager.lastExecutionError=null;tick();assert.match(rp.textContent,/Awaiting successful execution/);
routed.onExecuted({krea_resolution:[{...payload,loader_context:{upscale_model:context.upscale_model},settings:{desired_scale:'1.5×'}}]});assert.match(rp.textContent,/Live estimate/);
// Unrelated node/type and unavailable API cannot contaminate the dashboard.
app.extensionManager.lastExecutionError={prompt_id:'p2',node_id:'30',node_type:'Other',exception_message:'wrong node'};tick();assert.doesNotMatch(rp.textContent,/Calculation failed/);
app.extensionManager.lastExecutionError={prompt_id:'p3',node_id:'30',node_type:routed.comfyClass,exception_message:'failure again'};tick();assert.match(rp.textContent,/Calculation failed/);
routed.onExecuted({krea_resolution:[payload]});assert.match(rp.textContent,/Last backend result/);tick();assert.doesNotMatch(rp.textContent,/Calculation failed/);
// Background graphs do not update until visible.
sameId.widgets[0].panel.children=[];tick();assert.equal(sp.children.length,0);app.canvas.graph=sameId.graph;settings.set('WulfgaardWorks.Layout.Emblem',false);tick();assert.match(sp.textContent,/Last backend result/);
// All explicit removals release the shared clock. Removing twice is harmless.
for(const n of [calc,fresh,controller,lc,simple,routed,unknown,sameId])n.onRemoved();assert.equal(timers.size,0);sameId.onRemoved();assert.equal(timers.size,0);
sameId.onExecuted({krea_resolution:[payload]});sameId.onAdded();assert.equal(timers.size,1);assert.match(sp.textContent,/Awaiting execution/);sameId.onRemoved();assert.equal(timers.size,0);
console.log('v0.7 reliability tests passed: shared clock, reroutes, cycles, indirect stale state, workflow isolation, error recovery, background pause, teardown');

// v0.9.2: failed native dependency lookups must not discard backend history.
app.canvas = undefined;
app.extensionManager.workflow = undefined;
app.extensionManager.lastExecutionError = null;
settings.clear();

const brokenLink = () => {
    throw new TypeError(
        "Cannot read properties of undefined (reading 'getLinks')"
    );
};

for (const cls of [
    'KREAStudioResolutionController',
    'WulfgaardResolutionControllerSimple'
]) {
    const instrument = makeNode(cls);

    const source = {
        id: 61,
        comfyClass: 'EmptyImage',
        inputs: [],
        widgets: [{name:'width', value:1248}]
    };

    const subgraph = {
        id: 62,
        type: 'Subgraph',
        inputs: [{name:'external', link:7}],
        getInputNode: () => source
    };

    instrument.inputs = [
        {name:'upscale_model', link:1},
        {name:'image', link:2}
    ];

    instrument.getInputNode = i => [loader, subgraph][i];

    instrument.widgets = [
        nativeWidget('resolution_mode', 'Scale'),
        nativeWidget('target_scale', 2)
    ];

    extension.nodeCreated(instrument);
    const panel = instrument.widgets.at(-1).panel;

    const generated = {
        ...data,
        loader_context: null,
        settings: {
            resolution_mode: 'Scale',
            target_scale: 2
        },
        resolution_mode: 'Scale',
        desired_scale: 2,
        resize_factor: .5,
        source_width: 1248,
        source_height: 1664,
        source_megapixels: 2.076672,
        aspect_ratio: '3:4',
        target_width: 2496,
        target_height: 3328,
        output_megapixels: 8.306688,
        intermediate_width: 4992,
        intermediate_height: 6656,
        intermediate_megapixels: 33.226752,
        intermediate_buffer_gb: .398721024
    };

    // Resolvable subgraph with an external input.
    instrument.onExecuted({krea_resolution:[generated]});
    assert.match(panel.textContent, /2496 × 3328/);
    assert.match(panel.textContent, /Live preview unavailable/);

    // Observable upstream edits must still invalidate history.
    source.widgets[0].value = 1250;
    tick();
    assert.match(panel.textContent, /Dependencies changed/);

    // Reproduce the CREATE dependency-resolution exception.
    subgraph.getInputNode = brokenLink;
    instrument.onExecuted({krea_resolution:[generated]});

    assert.match(panel.textContent, /2496 × 3328/);
    assert.match(panel.textContent, /Last backend result · not live/);
    assert.match(panel.textContent, /upstream inspection incomplete/);

    // Observation must not destroy the historical result.
    tick();
    assert.doesNotMatch(panel.textContent, /Unable to display result/);

    // Settings changes cannot authorize an unverified live estimate.
    instrument.widgets[1].value = 3;
    tick();
    assert.doesNotMatch(panel.textContent, /Live estimate/);

    // Known dependencies remain observable despite an unknown branch.
    loader.widgets[0].value = 'Other model';
    tick();
    assert.match(panel.textContent, /Dependencies changed/);

    loader.widgets[0].value = 'Remacri';
    tick();

    // Resolving a previously unknown dependency requires re-execution.
    subgraph.getInputNode = () => source;
    tick();
    assert.match(panel.textContent, /Dependencies changed/);

    instrument.onExecuted({krea_resolution:[generated]});
    assert.match(panel.textContent, /2496 × 3328/);

    // Also handle exceptions at the instrument's own input boundary.
    instrument.getInputNode = i => {
        if (i === 1) return brokenLink();
        return loader;
    };

    instrument.onExecuted({krea_resolution:[generated]});
    assert.match(panel.textContent, /upstream inspection incomplete/);

    tick();
    assert.match(panel.textContent, /2496 × 3328/);

    instrument.onRemoved();
}

// Even known loaders cannot enable estimates with incomplete snapshots.
const guarded = makeNode('KREAStudioUpscaleCalculator');

guarded.inputs = [
    {name:'upscale_model', link:1},
    {name:'other', link:2}
];

guarded.getInputNode = i => i === 0 ? loader : brokenLink();
guarded.widgets = [nativeWidget('desired_scale', '1.5×')];

extension.nodeCreated(guarded);
const gp = guarded.widgets.at(-1).panel;

const guardedPayload = {
    ...payload,
    loader_context: {
        upscale_model: context.upscale_model
    },
    settings: {
        desired_scale: '1.5×'
    }
};

guarded.onExecuted({krea_resolution:[guardedPayload]});
assert.match(gp.textContent, /upstream inspection incomplete/);

guarded.widgets[0].value = '2×';
tick();
assert.doesNotMatch(gp.textContent, /Live estimate/);

// Recovery must require a new baseline.
guarded.inputs.pop();
tick();
assert.match(gp.textContent, /Dependencies changed/);

guarded.onExecuted({krea_resolution:[guardedPayload]});
assert.match(gp.textContent, /Live estimate/);

// Native link lookup failure must degrade to stale, not throw.
guarded.getInputLink = brokenLink;
tick();
assert.match(gp.textContent, /Inputs changed/);

delete guarded.getInputLink;
tick();
assert.match(gp.textContent, /Live estimate/);

// Native node lookup failure must behave equivalently.
guarded.getInputNode = brokenLink;
tick();
assert.match(gp.textContent, /Inputs changed/);

guarded.getInputNode = () => loader;
tick();
assert.match(gp.textContent, /Live estimate/);

guarded.onRemoved();
assert.equal(timers.size, 0);

console.log('v0.9.2 dependency failure regression cases passed');
