(() => {
if(document.getElementById('apc-klipper-panel'))return;
const host=document.createElement('div');host.id='apc-klipper-panel';
const root=host.attachShadow({mode:'open'});
const translations={"en":{"vin":"Input","vout":"Output","watts":"Power","vbat":"Battery","charge":"Battery charge","load":"Load","note":"Estimated power and battery charge","REDE":"ONLINE","BATERIA":"ON BATTERY","OFFLINE":"OFFLINE","power":"Activate Power Off","unavailable":"Control unavailable — open Miscellaneous","confirm":"Operate PW OFF? This may immediately cut printer power."},"pt":{"vin":"Entrada","vout":"Saída","watts":"Potência","vbat":"Bateria","charge":"Carga da bateria","load":"Utilização","note":"Potência e carga estimadas","REDE":"REDE","BATERIA":"BATERIA","OFFLINE":"OFFLINE","power":"Ativar Power Off","unavailable":"Controle indisponível — abra Diversos","confirm":"Acionar PW OFF? Isso pode desligar imediatamente a fonte da impressora."}};
function language(){
    try{const override=localStorage.getItem('apc-klipper.language');if(override==='pt'||override==='en')return override;}catch{}
    const node=document.querySelector('#app');
    let vm=node?.__vue__ || document.querySelector('.v-application')?.__vue__ || document.querySelector('.status-panel')?.__vue__;
    const locale=vm?.$store?.state?.gui?.general?.language || vm?.$i18n?.locale || document.documentElement.lang || navigator.language || 'en';
    return /^pt(?:[-_]|$)/i.test(locale)?'pt':'en';
}
let lang=language();let t=translations[lang];
root.innerHTML=`<style>:host{display:block;width:100%;font:inherit;color:inherit}#body{padding:12px 16px;font-size:14px}.line{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-top:8px}.bar{height:5px;background:#484848;border-radius:3px;overflow:hidden;margin-top:4px}.bar i{display:block;height:100%;width:0;background:#4caf50}#usagebar{background:#2196f3}small{display:block;opacity:.65;margin-top:6px}.power-row{display:flex;align-items:center;justify-content:space-between;border-top:1px solid #8883;padding:10px 16px;font-size:14px}.power-row button{background:none;border:0;color:inherit;cursor:pointer;padding:0 4px;display:flex;align-items:center;min-height:24px}.power-row button:disabled{opacity:.4;cursor:default}.power-row svg{width:24px;height:24px;fill:currentColor}</style><div id="body"><div class="line"><span><span data-i18n="vin">${t.vin}</span> <b id="vin">—</b></span><span><span data-i18n="vout">${t.vout}</span> <b id="vout">—</b></span></div><div class="line"><span data-i18n="watts">${t.watts}</span> <b id="watts">—</b></div><div class="line"><span data-i18n="vbat">${t.vbat}</span> <b id="vbat">—</b></div><div class="line"><span data-i18n="charge">${t.charge}</span> <b id="charge">—</b></div><div class="bar"><i id="chargebar"></i></div><div class="line"><span data-i18n="load">${t.load}</span> <b id="load">—</b></div><div class="bar"><i id="usagebar"></i></div><small><span data-i18n="note">${t.note}</span></small></div><div class="power-row" id="power-row" style="display:none"><span>PW OFF</span><button id="power" type="button" aria-label="PW OFF" disabled>—</button></div>`;
const state=document.createElement('span');state.id='apc-klipper-state';state.textContent='OFFLINE';state.style.cssText='font-size:14px;font-weight:600;margin:0 12px;color:#aaa;white-space:nowrap';
const style=document.createElement('style');
style.textContent=`
.apc-klipper-native-body > :not(#apc-klipper-panel){display:none!important}
.apc-klipper-native-title > .v-icon{display:none!important}
.apc-klipper-native-title > .subheading{font-size:0!important}
.apc-klipper-native-title > .subheading::after{content:var(--apc-ups-title,"APC UPS");font-size:16px}
.apc-klipper-native-title::before{content:"";display:inline-block;width:24px;height:24px;margin-right:8px;background:currentColor;clip-path:polygon(46% 4%,76% 4%,56% 42%,84% 42%,28% 96%,42% 55%,16% 55%)}
`;
document.head.appendChild(style);
let activeBody=null,activeTitle=null;
let lastCapacity=null,lastManufacturer='APC';
function syncTitle(){if(activeTitle)activeTitle.style.setProperty('--apc-ups-title',JSON.stringify(lastCapacity ? `${lastManufacturer} ${lastCapacity}VA` : `${lastManufacturer} UPS`));}
function clear(){
    if(activeBody)activeBody.classList.remove('apc-klipper-native-body');
    if(activeTitle){activeTitle.classList.remove('apc-klipper-native-title');activeTitle.style.removeProperty('--apc-ups-title');}
    host.remove();state.remove();activeBody=null;activeTitle=null;
}
function mount(){
    const status=document.querySelector('.v-card.status-panel');
    const target=status && Array.from(document.querySelectorAll('.v-card.panel')).find(card=>{
        const title=card.querySelector('.panel-toolbar .subheading')?.textContent?.trim()||'';
        return title.toLowerCase()==='apc_ups';
    });
    const header=target?.querySelector('.panel-toolbar');
    const title=header?.querySelector('.v-toolbar__title');
    // Use the native collapsible content wrapper; never hide the toolbar.
    const body=header?.nextElementSibling;
    if(!body||!title||body.parentElement!==header.parentElement||body.tagName!=='DIV'){clear();return;}
    if(activeBody!==body||activeTitle!==title){clear();activeBody=body;activeTitle=title;}
    if(host.parentElement!==body)body.appendChild(host);
    body.classList.add('apc-klipper-native-body');
    title.classList.add('apc-klipper-native-title');syncTitle();
    const spacer=header.querySelector('.spacer');
    if(spacer && state.previousElementSibling!==spacer)spacer.after(state);
    else if(!spacer && state.parentElement!==title.parentElement)title.after(state);
}

// Keep the Vue-owned control in place. The shortcut forwards only a deliberate
// user click to that exact native button, never sends its own G-code.
const power=root.getElementById('power');
let nativePower=null;
function syncPower(){
    let optIn=false;
    try{optIn=localStorage.getItem('apc-klipper.enable-power')==='true';}catch{}
    root.getElementById('power-row').style.display=optIn?'flex':'none';
    if(!optIn){nativePower=null;power.disabled=true;return;}
    const matches=Array.from(document.querySelectorAll('.v-card.panel .v-subheader._fan-slider-subheader')).filter(row=>
        Array.from(row.children).some(e=>e.tagName==='SPAN'&&e.textContent.trim()==='PW OFF'));
    const row=matches.length===1?matches[0]:null;
    const buttons=row?row.querySelectorAll('button.v-icon--link'):[];
    nativePower=buttons.length===1?buttons[0]:null;
    const svg=nativePower?.querySelector('svg');
    const path=svg?.querySelector('path')?.getAttribute('d');
    const enabled=!!(nativePower?.isConnected && svg && path && !nativePower.disabled && nativePower.getAttribute('aria-disabled')!=='true' && !nativePower.classList.contains('v-icon--disabled'));
    root.getElementById('power-row').style.display=enabled?'flex':'none';
    power.disabled=!enabled;
    power.title=enabled?t.power:t.unavailable;
    const signature=enabled?path:'';
    if(power.dataset.signature!==signature){
        power.dataset.signature=signature;
        power.replaceChildren();
        if(enabled)power.appendChild(svg.cloneNode(true));
        else power.textContent='—';
    }
}
power.addEventListener('click',event=>{
    if(!event.isTrusted)return;
    syncPower();
    const original=nativePower;
    if(power.disabled||!original)return;
    if(!window.confirm(t.confirm))return;
    syncPower();
    if(!power.disabled && nativePower===original && original.isConnected)original.click();
});

let lastStatus='OFFLINE';
function refresh(){mount();const next=language();if(next!==lang){lang=next;t=translations[lang];for(const e of root.querySelectorAll('[data-i18n]'))e.textContent=t[e.dataset.i18n];state.textContent=t[lastStatus];}syncPower();}
refresh();
const observer=new MutationObserver(refresh);
observer.observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:['d','disabled','aria-disabled']});
setInterval(refresh,1000);
const el=id=>root.getElementById(id);
function render(d){if(!d||!['REDE','BATERIA'].includes(d.status)||!Number.isFinite(d.timestamp)||Math.abs(Date.now()/1000-d.timestamp)>10)d={status:'OFFLINE'};if(d.status!=='OFFLINE'){lastCapacity=Number.isFinite(d.nominal_va)&&d.nominal_va>0?Math.round(d.nominal_va):null;lastManufacturer=d.backend==='nut'?String(d.manufacturer||'UPS').slice(0,32):'APC';}syncTitle();lastStatus=d.status;state.textContent=t[d.status];state.style.color=d.status==='REDE'?'#81c784':d.status==='BATERIA'?'#ffb74d':'#aaa';for(const [k,n,u] of [['vin',1,'V'],['vout',1,'V'],['watts',1,'W'],['vbat',2,'V'],['charge',0,'%'],['load',1,'%']])el(k).textContent=typeof d[k]==='number'?d[k].toFixed(n).replace('.',lang==='pt'?',':'.')+' '+u:'—';for(const [i,k] of [['chargebar','charge'],['usagebar','load']])el(i).style.width=Math.max(0,Math.min(100,d[k]||0))+'%';}
async function poll(){const c=new AbortController(),t=setTimeout(()=>c.abort(),3000);try{const r=await fetch('/apc-klipper/status.json',{cache:'no-store',signal:c.signal});if(!r.ok)throw Error();render(await r.json());}catch{render(null);}finally{clearTimeout(t);setTimeout(poll,1000);}}poll();
})();
