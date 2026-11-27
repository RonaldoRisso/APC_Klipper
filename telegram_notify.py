#!/usr/bin/env python3
import json, time, sys, urllib.request, urllib.parse, threading
from pathlib import Path
from collections import deque
CONFIG=Path('/etc/apc-klipper/telegram.json')
STATUS=Path('/run/apc-klipper/status.json')
LANG='en'
EN={"📊 Consultar status":"📊 Check status","⚪ Estado: OFFLINE":"⚪ State: OFFLINE","Sem telemetria USB recente.":"No recent USB telemetry.","📊 Status do APC Klipper":"📊 APC Klipper status","Estado:":"State:","🔌 Entrada:":"🔌 Input:","⚡ Saída:":"⚡ Output:","💡 Potência:":"💡 Power:","🔋 Bateria:":"🔋 Battery:","Carga:":"Charge:","Utilização:":"Load:","Potência e carga estimadas.":"Estimated power and battery charge.","Bateria: {}% | {} V":"Battery: {}% | {} V","Potência: {} W | Uso: {}%":"Power: {} W | Load: {}%","Telegram: falha ao responder consulta":"Telegram: failed to answer query","Telegram: consulta indisponivel; nova tentativa em 10 s":"Telegram: query unavailable; retrying in 10 s","APC Klipper: teste de notificação OK":"APC Klipper: notification test OK","Mensagem enviada":"Message sent","🔴 Klipper: queda de energia":"🔴 Klipper: power outage","🟢 Klipper: rede elétrica restaurada":"🟢 Klipper: mains power restored","⚠️ Klipper: comunicação com APC perdida":"⚠️ Klipper: APC communication lost","🟢 Klipper: comunicação com APC restaurada":"🟢 Klipper: APC communication restored","⚠️ Klipper: bateria abaixo de ":"⚠️ Klipper: battery below ","Telegram: configuração ou comunicação inválida":"Telegram: invalid configuration or communication"}
def tr(text):
    return text if LANG=='pt' else EN.get(text,text)
def state_label(state):
    return state if LANG=='pt' else {'REDE':'ONLINE','BATERIA':'ON BATTERY'}.get(state,state)
def keyboard():
    return {'keyboard':[[{'text':tr('📊 Consultar status')}]],'resize_keyboard':True,'is_persistent':True}
def api(cfg,method,data,timeout=6):
    url='https://api.telegram.org/bot'+cfg['token']+'/'+method
    req=urllib.request.Request(url,data=json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=timeout) as r:
        result=json.load(r)
    if not result.get('ok'): raise RuntimeError('Telegram rejected request')
    return result.get('result')
def send(cfg,msg):
    return api(cfg,'sendMessage',{'chat_id':cfg['chat_id'],'text':msg,'reply_markup':keyboard()})
def read_status():
    try:
        d=json.loads(STATUS.read_text())
        if d['status'] in ('REDE','BATERIA') and abs(time.time()-d['timestamp'])<=10: return d
    except (OSError,ValueError,KeyError,TypeError): pass
    return {'status':'OFFLINE'}
def fmt(d,key,precision,unit):
    value=d.get(key)
    return (f'{value:.{precision}f}'.replace('.',',' if LANG=='pt' else '.')+' '+unit) if isinstance(value,(int,float)) else '—'
def bar(d,key):
    value=d.get(key)
    if not isinstance(value,(int,float)): return '—'
    n=max(0,min(10,round(value/10)))
    return '█'*n+'░'*(10-n)
def status_message():
    d=read_status()
    state=d['status']
    if state=='OFFLINE': return '📊 APC Klipper\n'+tr('⚪ Estado: OFFLINE')+'\n'+tr('Sem telemetria USB recente.')
    icon='🟢' if state=='REDE' else '🟠'
    return '\n'.join([
        tr('📊 Status do APC Klipper'), '', f'{icon} '+tr('Estado:')+' '+state_label(state),
        tr('🔌 Entrada:')+' '+fmt(d,'vin',1,'V'),
        tr('⚡ Saída:')+' '+fmt(d,'vout',1,'V'),
        tr('💡 Potência:')+' '+fmt(d,'watts',1,'W'),
        tr('🔋 Bateria:')+' '+fmt(d,'vbat',2,'V'), '',
        tr('Carga:')+' '+fmt(d,'charge',0,'%'),bar(d,'charge'),
        tr('Utilização:')+' '+fmt(d,'load',1,'%'),bar(d,'load'), '',
        tr('Potência e carga estimadas.')])
def detail(d):
    return ('\n'+tr('Bateria: {}% | {} V')+'\n'+tr('Potência: {} W | Uso: {}%')).format(*(d.get(k) if d.get(k) is not None else '—' for k in ('charge','vbat','watts','load')))
def queries(cfg):
    offset=None
    while True:
        try:
            params={'timeout':20,'allowed_updates':['message']}
            if offset is not None: params['offset']=offset
            updates=api(cfg,'getUpdates',params,timeout=30)
            for update in updates:
                offset=update['update_id']+1
                msg=update.get('message',{})
                if str(msg.get('chat',{}).get('id'))!=str(cfg['chat_id']): continue
                # Ignore stale requests after downtime, and never accept commands from another chat.
                if time.time()-msg.get('date',0)>120: continue
                command=msg.get('text','').strip()
                if command in ('📊 Consultar status','📊 Check status') or command.split('@',1)[0] in ('/status','/start','/help'):
                    try: send(cfg,status_message())
                    except Exception: print(tr('Telegram: falha ao responder consulta'),file=sys.stderr,flush=True)
        except Exception:
            print(tr('Telegram: consulta indisponivel; nova tentativa em 10 s'),file=sys.stderr,flush=True)
            time.sleep(10)
def main():
    global LANG
    cfg=json.loads(CONFIG.read_text())
    LANG='pt' if str(cfg.get('language','en')).lower().startswith('pt') else 'en'
    if not cfg.get('enabled'): return
    if '--test' in sys.argv:
        send(cfg,tr('APC Klipper: teste de notificação OK')); print(tr('Mensagem enviada')); return
    threading.Thread(target=queries,args=(cfg,),daemon=True).start()
    previous=None; thresholds=set(); pending=deque(maxlen=100); retry_at=0
    while True:
        d=read_status()
        state=d['status']
        if state!=previous:
            if state=='BATERIA': pending.append(tr('🔴 Klipper: queda de energia')+detail(d))
            elif state=='REDE' and previous=='BATERIA': pending.append(tr('🟢 Klipper: rede elétrica restaurada')+detail(d))
            elif state=='OFFLINE' and previous is not None: pending.append(tr('⚠️ Klipper: comunicação com APC perdida'))
            elif previous=='OFFLINE' and state=='REDE': pending.append(tr('🟢 Klipper: comunicação com APC restaurada')+detail(d))
            if state=='REDE': thresholds.clear()
            previous=state
        if state=='BATERIA':
            for limit in (30,15):
                if isinstance(d.get('charge'),(int,float)) and d['charge']<=limit and limit not in thresholds:
                    pending.append(tr('⚠️ Klipper: bateria abaixo de ')+str(limit)+'%'+detail(d)); thresholds.add(limit)
        if pending and time.monotonic()>=retry_at:
            try: send(cfg,pending[0]); pending.popleft()
            except Exception: retry_at=time.monotonic()+15
        time.sleep(1)
if __name__=='__main__':
    try: main()
    except Exception: print(tr('Telegram: configuração ou comunicação inválida'),file=sys.stderr); sys.exit(1)
