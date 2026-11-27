#!/usr/bin/env python3
import json, time, sys, urllib.request, urllib.parse, threading
from pathlib import Path
from collections import deque
CONFIG=Path('/etc/apc-klipper/telegram.json')
STATUS=Path('/run/apc-klipper/status.json')
BUTTON='📊 Consultar status'
KEYBOARD={'keyboard':[[{'text':BUTTON}]],'resize_keyboard':True,'is_persistent':True}
def api(cfg,method,data,timeout=6):
    url='https://api.telegram.org/bot'+cfg['token']+'/'+method
    req=urllib.request.Request(url,data=json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=timeout) as r:
        result=json.load(r)
    if not result.get('ok'): raise RuntimeError('Telegram rejected request')
    return result.get('result')
def send(cfg,msg):
    return api(cfg,'sendMessage',{'chat_id':cfg['chat_id'],'text':msg,'reply_markup':KEYBOARD})
def read_status():
    try:
        d=json.loads(STATUS.read_text())
        if d['status'] in ('REDE','BATERIA') and abs(time.time()-d['timestamp'])<=10: return d
    except (OSError,ValueError,KeyError,TypeError): pass
    return {'status':'OFFLINE'}
def fmt(d,key,precision,unit):
    value=d.get(key)
    return (f'{value:.{precision}f}'.replace('.',',')+' '+unit) if isinstance(value,(int,float)) else '—'
def bar(d,key):
    value=d.get(key)
    if not isinstance(value,(int,float)): return '—'
    n=max(0,min(10,round(value/10)))
    return '█'*n+'░'*(10-n)
def status_message():
    d=read_status()
    state=d['status']
    if state=='OFFLINE': return '📊 APC Klipper\n⚪ Estado: OFFLINE\nSem telemetria USB recente.'
    icon='🟢' if state=='REDE' else '🟠'
    return '\n'.join([
        '📊 Status do APC Klipper', '', f'{icon} Estado: {state}',
        '🔌 Entrada: '+fmt(d,'vin',1,'V'),
        '⚡ Saída: '+fmt(d,'vout',1,'V'),
        '💡 Potência: '+fmt(d,'watts',1,'W'),
        '🔋 Bateria: '+fmt(d,'vbat',2,'V'), '',
        'Carga: '+fmt(d,'charge',0,'%'),bar(d,'charge'),
        'Utilização: '+fmt(d,'load',1,'%'),bar(d,'load'), '',
        'Potência e carga estimadas.'])
def detail(d):
    return '\nBateria: {}% | {} V\nPotência: {} W | Uso: {}%'.format(d.get('charge','—'),d.get('vbat','—'),d.get('watts','—'),d.get('load','—'))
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
                if command==BUTTON or command.split('@',1)[0] in ('/status','/start','/help'):
                    try: send(cfg,status_message())
                    except Exception: print('Telegram: falha ao responder consulta',file=sys.stderr,flush=True)
        except Exception:
            print('Telegram: consulta indisponivel; nova tentativa em 10 s',file=sys.stderr,flush=True)
            time.sleep(10)
def main():
    cfg=json.loads(CONFIG.read_text())
    if not cfg.get('enabled'): return
    if '--test' in sys.argv:
        send(cfg,'APC Klipper: teste de notificação OK'); print('Mensagem enviada'); return
    threading.Thread(target=queries,args=(cfg,),daemon=True).start()
    previous=None; thresholds=set(); pending=deque(maxlen=100); retry_at=0
    while True:
        d=read_status()
        state=d['status']
        if state!=previous:
            if state=='BATERIA': pending.append('🔴 Klipper: queda de energia'+detail(d))
            elif state=='REDE' and previous=='BATERIA': pending.append('🟢 Klipper: rede elétrica restaurada'+detail(d))
            elif state=='OFFLINE' and previous is not None: pending.append('⚠️ Klipper: comunicação com APC perdida')
            elif previous=='OFFLINE' and state=='REDE': pending.append('🟢 Klipper: comunicação com APC restaurada'+detail(d))
            if state=='REDE': thresholds.clear()
            previous=state
        if state=='BATERIA':
            for limit in (30,15):
                if d.get('charge',100)<=limit and limit not in thresholds:
                    pending.append('⚠️ Klipper: bateria abaixo de '+str(limit)+'%'+detail(d)); thresholds.add(limit)
        if pending and time.monotonic()>=retry_at:
            try: send(cfg,pending[0]); pending.popleft()
            except Exception: retry_at=time.monotonic()+15
        time.sleep(1)
if __name__=='__main__':
    try: main()
    except Exception: print('Telegram: configuração ou comunicação inválida',file=sys.stderr); sys.exit(1)
