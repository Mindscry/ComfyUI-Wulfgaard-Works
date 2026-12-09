"""Optional development-only Chromium test (pip install playwright).
Uses actual dashboard code/CSS in an inline simulated host, not ComfyUI.
Usage: python tests/browser_smoke.py [optional screenshot path]
"""
import contextlib
import base64
import re
import io
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nodes.resolution_controller import KREAResolutionController

HTML = '''<!doctype html><meta charset="utf-8"><title>Wulfgaard Works v0.7 layout test</title>
<style>body{background:#111714;color:#e0dfd5;font:14px system-ui;padding:20px}main{display:flex;gap:20px;align-items:flex-start}.node{background:#262b28;padding:10px;border:1px solid #50554f;border-radius:8px;box-sizing:border-box}.title{font-weight:bold;height:30px}.panel-host{height:calc(100% - 30px);width:100%}</style>
<h2>Wulfgaard Works v0.7 — browser smoke test</h2><p>Real dashboard code; simulated node host (native sockets not shown).</p><main></main>
<script type="module">
import {app} from './scripts/app.js';
import './extensions/WW/resolution_readout.js';
window.app=app;window.nodes=[];
window.createNode=(policy, title)=>{
 const el=document.createElement('div');el.className='node'; const h=document.createElement('div');h.className='title';h.textContent=title;const host=document.createElement('div');host.className='panel-host';el.append(h,host);document.querySelector('main').append(el);
 const node={comfyClass:'WulfgaardResolutionControllerSimple',size:[360,555],widgets:[],graph:{},properties:{'wulfgaard.layout':policy},
 addDOMWidget(name,type,panel,options){host.append(panel);this.widgets.push({name,panel,options});return this.widgets.at(-1)},
 computeSize(){return [340,this.widgets.at(-1).options.getMinHeight()+50]},
 setSize(size){this.size=size;el.style.width=size[0]+'px';el.style.height=size[1]+'px'}, setDirtyCanvas(){},
 };app.ext.find(e=>e.nodeCreated).nodeCreated(node);window.nodes.push(node);return node;
};window.ready=true;
</script>'''
APP = '''export const app={ext:[],values:new Map(),registerExtension(e){this.ext.push(e)},extensionManager:{setting:{get(id){return app.values.get(id)}}}};'''

def payload(scale, native=4, w=5442, h=1530):
    with contextlib.redirect_stdout(io.StringIO()):
        return KREAResolutionController().calculate(SimpleNamespace(shape=(1,h,w,3)),SimpleNamespace(scale=native),'Scale',scale,4,3840)['ui']

def main():
    # Inline fixture: actual DOM/CSS behavior, without starting a web server.
    # The import/asset URLs are adapted only in this test fixture; real module
    # loading and asset serving are verified separately on the ComfyUI host.
    files = ['shared/components.js','shared/formatting.js','shared/settings.js','shared/layout.js','shared/lifecycle.js','shared/dependencies.js','resolution_readout.js']
    source = '\n'.join(re.sub(r'^import .*;\s*$', '', (ROOT/'web'/f).read_text(), flags=re.M).replace('export ', '') for f in files)
    image = 'data:image/png;base64,' + base64.b64encode((ROOT/'web/shared/wolf.png').read_bytes()).decode('ascii')
    source = source.replace('new URL("./wolf.png", import.meta.url).href', repr(image))
    source = source.replace('new URL("./wulfgaard_theme.css", import.meta.url).href', '"data:text/css,"')
    bootstrap = APP.replace('export ', '') + '\n' + source + '\n' + HTML.split('<script type="module">')[1].split('</script>')[0]
    bootstrap = re.sub(r'^import .*;\s*$', '', bootstrap, flags=re.M)
    with sync_playwright() as pw:
        executable=shutil.which('chromium') or shutil.which('google-chrome')
        browser=pw.chromium.launch(executable_path=executable, args=['--no-sandbox']) if executable else pw.chromium.launch()
        page=browser.new_page(viewport={'width':1220,'height':850},device_scale_factor=1)
        errors=[]
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.set_content(HTML.split('<script type="module">')[0])
        page.add_style_tag(content=(ROOT/'web/shared/wulfgaard_theme.css').read_text())
        page.add_script_tag(content=bootstrap)
        page.wait_for_function('window.ready',timeout=5000)
        page.evaluate('''()=>{createNode('Fixed','Fixed — manual height');createNode('Adaptive','Adaptive — grow only');createNode('Auto-Fit','Auto-Fit — fit content');nodes.forEach(n=>n.setSize([360,280]));}''')
        page.wait_for_timeout(350)
        page.evaluate('(msg)=>nodes.forEach(n=>n.onExecuted(msg))',payload(.01))
        page.wait_for_timeout(750)
        heights=page.evaluate('nodes.map(n=>n.size[1])')
        assert heights[0]==280, heights
        assert heights[1]>280 and heights[1]<=650,heights
        assert heights[2]>280, heights
        scroll=page.evaluate('nodes.map(n=>{const b=n.widgets[0].panel.querySelector(".ks-scroll");return b.scrollHeight-b.clientHeight})')
        assert scroll[0]>0,scroll
        assert scroll[2]<=0,scroll
        assert page.locator('.ks-emblem').count()==3
        assert page.locator('.ks-emblem').evaluate_all('els=>els.every(e=>e.complete&&e.naturalWidth>0)')
        assert page.locator('.ks-warning-count').count()==3
        # Explicit Fit to Content on a fixed instrument must eliminate overflow,
        # not merely get within a few pixels of the correct height.
        page.evaluate('''()=>{const opts=[];nodes[0].getExtraMenuOptions(null,opts);opts.find(o=>o?.submenu).submenu.options.at(-1).callback()}''')
        page.wait_for_timeout(350)
        fixed_overflow=page.evaluate('''()=>{const b=nodes[0].widgets[0].panel.querySelector('.ks-scroll');return b.scrollHeight-b.clientHeight}''')
        assert fixed_overflow<=0,fixed_overflow
        page.evaluate('nodes[0].setSize([360,280])')
        if len(sys.argv)>1:page.screenshot(path=sys.argv[1],full_page=True)
        # Fixed and Adaptive preserve manually selected height on stable content.
        page.evaluate('nodes[1].setSize([360,330])')
        page.wait_for_timeout(750)
        assert page.evaluate('nodes[1].size[1]')==330
        # Auto-fit shrinks for genuinely shorter content. Adaptive never shrinks.
        page.evaluate('(msg)=>nodes.forEach(n=>n.onExecuted(msg))',payload(1,2,512,512))
        page.wait_for_timeout(750)
        end=page.evaluate('nodes.map(n=>n.size[1])')
        assert end[0]==280
        assert end[1]>=330
        assert end[2]<heights[2],(end,heights)
        # Native preferences update appearance without touching outputs.
        page.evaluate("app.values.set('WulfgaardWorks.Layout.Emblem',false)")
        page.wait_for_timeout(400)
        assert page.locator('.ks-emblem').count()==0
        assert not errors,errors
        print('Chromium smoke passed:',heights,'scroll overflow:',scroll,'after shorter content:',end)
        browser.close()

if __name__=='__main__':main()
