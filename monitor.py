#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Formulas adapted from NUT microsol-apc (Silvino B. Magalhaes,
# Roberto Panerai Velloso, Ygor A. S. Regados).
import json, math, os, time
from pathlib import Path
import serial
STATUS=Path('/run/apc-klipper/status.json')
def decode(p):
    flags=p[20]; battery=bool(flags&32); charging=bool(flags&2)
    vin=1.8*p[2]+2.224; vbat=.1513*p[3]+.7153
    if battery:
        current=.1303*p[5]+.468
        relay=(p[6]&0x28)>>3
        a=[5.59,9.47,13.7,0,0,0,0,0][relay]
        b=[5.4,6.5,17.6,0,0,0,0,0][relay]
        vout=None
        if a:
            vout=1.5091*(vbat*math.sqrt(p[1]/64)*a-current*b)+1.5823
            if current>4: vout+=current*4
            if current>3: vout+=current*2
            elif vout>.9: vout+=current/3
            else: vout-=5
            vout=max(100,vout)
    else:
        current=.1264*p[5]+.522; vout=.9266*p[1]+5.0694
    va=current*vout if vout is not None else None
    watts=.1127*(p[7]+256*p[8])+50.031
    if va is not None and watts>va: va,watts=watts,va
    if not flags&8: vout=watts=va=0
    charge=max(0,min(100,100*(vbat-20)/((29.5 if charging else 27)-20)))
    return dict(status='BATERIA' if battery else 'REDE',charge=round(charge,1),vbat=round(vbat,2),watts=round(watts,1),vin=round(vin,1),vout=round(vout,1) if vout is not None else None,load=round(va/1500*100,1) if va is not None else None)
def find_port():
    matches=[]
    for tty in Path('/sys/class/tty').glob('ttyACM*'):
        for parent in tty.resolve().parents:
            try:
                if (parent/'idVendor').read_text().strip()=='051d' and (parent/'idProduct').read_text().strip()=='c812':
                    matches.append('/dev/'+tty.name); break
            except OSError: pass
    if len(matches)!=1: raise RuntimeError('Expected one APC 051d:c812')
    return matches[0]
def publish(data):
    data['timestamp']=time.time()
    tmp=STATUS.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,allow_nan=False))
    os.replace(tmp,STATUS)
def main():
    while True:
        try:
            with serial.Serial(find_port(),9600,timeout=1,exclusive=True) as s:
                buf=bytearray(); last=time.monotonic()
                while True:
                    buf.extend(s.read(256))
                    while len(buf)>=25:
                        p=buf[:25]
                        if p[0]==190 and p[24]==254 and sum(p[:23])%256==p[23]:
                            del buf[:25]; publish(decode(p)); last=time.monotonic()
                        else: del buf[0]
                    if time.monotonic()-last>8: raise RuntimeError('No valid packets')
        except (OSError,RuntimeError,serial.SerialException) as e:
            publish({'status':'OFFLINE'})
            print(str(e),flush=True); time.sleep(5)
if __name__=='__main__': main()
