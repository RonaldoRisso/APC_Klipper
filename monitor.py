#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Formulas adapted from NUT microsol-apc (Silvino B. Magalhaes,
# Roberto Panerai Velloso, Ygor A. S. Regados).
import json, math, os, time, subprocess, re
from pathlib import Path
import serial
STATUS=Path('/run/apc-klipper/status.json')
def decode_190(p):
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
# Model coefficient tables from NUT microsol-apc.h, blob 9390a773d79de5ab644fc7a24bb49f6fe78fc09a.
PROFILES = {183:{"name":"BZ2200I-BR","NOMINAL_POWER":2200,"OUTPUT_VOLTAGE_MULTIPLIER_A":[[1.831,1.831,1.831,1.831,1.831,1.831,1.831,1.831],[0.1566,0.1566,0.1566,0.1566,0.1566,0.1566,0.1566,0.1566]],"OUTPUT_VOLTAGE_MULTIPLIER_B":[[-2.1374,-2.1374,-2.1374,-2.1374,-2.1374,-2.1374,-2.1374,-2.1374],[204.93,204.93,204.93,204.93,204.93,204.93,204.93,204.93]],"OUTPUT_CURRENT_MULTIPLIER_A":[0.0892999991774559,0.09070000052452087],"OUTPUT_CURRENT_MULTIPLIER_B":[0.09350000321865082,0.14550000429153442],"INPUT_VOLTAGE_MULTIPLIER_A":[1.7937,1.7937],"INPUT_VOLTAGE_MULTIPLIER_B":[1.854,1.854],"BATTERY_VOLTAGE_MULTIPLIER_A":0.1551,"BATTERY_VOLTAGE_MULTIPLIER_B":0.0654,"REAL_POWER_CURVE_SELECTOR_A1":[0.24,0.26,0,0,0.24,0.26,0,0.28],"REAL_POWER_CURVE_SELECTOR_B1":[83.15,81.23,0,0,83.49,79.05,0,85.67],"REAL_POWER_CURVE_SELECTOR_A2":[0.0763,0.081,0.0919,0,0.0741,0.0828,0,0.0938],"REAL_POWER_CURVE_SELECTOR_B2":[81.732,94.459,86.686,0,84.657,84.999,0,78.097],"REAL_POWER_CURVE_SELECTOR_A3":[0.0744,0.0808,0.0885,0,0.0732,0.084,0,0.0955],"REAL_POWER_CURVE_SELECTOR_B3":[122.06,122.9,125.75,0,120.39,108.52,0,92.239],"REAL_POWER_MULTIPLIER_A1":[0.08040007075206226,0.0894,0.0999,0,0.0813,0.0905,0,0.1005],"REAL_POWER_MULTIPLIER_B1":[45.292,41.928,41.727,0,40.269,41.81,0,43.458],"REAL_POWER_MULTIPLIER_A2":[0.08630063689870031,0.0946,0.1068,0,0.086,0.0967,0,0.1088],"REAL_POWER_MULTIPLIER_B2":[8.3927,9.2393,8.2852,0,8.301,6.7636,0,8.2842],"REAL_POWER_MULTIPLIER_A3":[0.0896001146881468,0.0991,0.1116,0,0.0967,0.1068,0,0.1169],"REAL_POWER_MULTIPLIER_B3":[-31.115,-33.777,-33.826,0,-59.513,-57.729,0,-41.333],"MAX_BATTERY_VOLTAGE":[27,29.5],"MIN_BATTERY_VOLTAGE":20},190:{"name":"BZ1500-BR family","NOMINAL_POWER":1500,"OUTPUT_VOLTAGE_MULTIPLIER_A":[[0.9266,0.9266,0.9266,0.9266,0.9266,0.9266,0.9266,0.9266],[5.59,9.47,13.7,0,0,0,0,0]],"OUTPUT_VOLTAGE_MULTIPLIER_B":[[5.0694,5.0694,5.0694,5.0694,5.0694,5.0694,5.0694,5.0694],[5.4,6.5,17.6,0,0,0,0,0]],"OUTPUT_CURRENT_MULTIPLIER_A":[0.1264,0.1303],"OUTPUT_CURRENT_MULTIPLIER_B":[0.522,0.468],"INPUT_VOLTAGE_MULTIPLIER_A":[1.8,1.8],"INPUT_VOLTAGE_MULTIPLIER_B":[2.224,2.224],"BATTERY_VOLTAGE_MULTIPLIER_A":0.1513,"BATTERY_VOLTAGE_MULTIPLIER_B":0.7153,"REAL_POWER_CURVE_SELECTOR_A1":[0,0,0,0,0,0,0,0],"REAL_POWER_CURVE_SELECTOR_B1":[0,0,0,0,0,0,0,0],"REAL_POWER_CURVE_SELECTOR_A2":[0,0,0,0,0,0,0,0],"REAL_POWER_CURVE_SELECTOR_B2":[0,0,0,0,0,0,0,0],"REAL_POWER_CURVE_SELECTOR_A3":[0,0,0,0,0,0,0,0],"REAL_POWER_CURVE_SELECTOR_B3":[0,0,0,0,0,0,0,0],"REAL_POWER_MULTIPLIER_A1":[0.1127,0.1127,0.1127,0.1127,0.1127,0.1127,0.1127,0.1127],"REAL_POWER_MULTIPLIER_B1":[50.031,50.031,50.031,50.031,50.031,50.031,50.031,50.031],"REAL_POWER_MULTIPLIER_A2":[0.1127,0.1127,0.1127,0.1127,0.1127,0.1127,0.1127,0.1127],"REAL_POWER_MULTIPLIER_B2":[50.031,50.031,50.031,50.031,50.031,50.031,50.031,50.031],"REAL_POWER_MULTIPLIER_A3":[0.1127,0.1127,0.1127,0.1127,0.1127,0.1127,0.1127,0.1127],"REAL_POWER_MULTIPLIER_B3":[50.031,50.031,50.031,50.031,50.031,50.031,50.031,50.031],"MAX_BATTERY_VOLTAGE":[27,29.5],"MIN_BATTERY_VOLTAGE":20},191:{"name":"BZ2200BI-BR","NOMINAL_POWER":2200,"OUTPUT_VOLTAGE_MULTIPLIER_A":[[1,1,1,1,1,1,1,1],[1.26,1.26,1.26,1.26,1.26,1.26,1.26,1.26]],"OUTPUT_VOLTAGE_MULTIPLIER_B":[[20,20,20,20,20,20,20,20],[-5.91,-5.91,-5.91,-5.91,-5.91,-5.91,-5.91,-5.91]],"OUTPUT_CURRENT_MULTIPLIER_A":[0.13819999992847443,0.08959999680519104],"OUTPUT_CURRENT_MULTIPLIER_B":[0.12999999523162842,0.1881999969482422],"INPUT_VOLTAGE_MULTIPLIER_A":[1.4825,1.4952],"INPUT_VOLTAGE_MULTIPLIER_B":[0.0853,-2.4241],"BATTERY_VOLTAGE_MULTIPLIER_A":0.1543,"BATTERY_VOLTAGE_MULTIPLIER_B":0.1414,"REAL_POWER_CURVE_SELECTOR_A1":[0.24,0.26,0,0,0.24,0.26,0,0.28],"REAL_POWER_CURVE_SELECTOR_B1":[83.15,81.23,0,0,83.49,79.05,0,85.67],"REAL_POWER_CURVE_SELECTOR_A2":[0.0763,0.081,0.0919,0,0.0741,0.0828,0,0.0938],"REAL_POWER_CURVE_SELECTOR_B2":[81.732,94.459,86.686,0,84.657,84.999,0,78.097],"REAL_POWER_CURVE_SELECTOR_A3":[0.0744,0.0808,0.0885,0,0.0732,0.084,0,0.0955],"REAL_POWER_CURVE_SELECTOR_B3":[122.06,122.9,125.75,0,120.39,108.52,0,92.239],"REAL_POWER_MULTIPLIER_A1":[0.08040007075206226,0.0894,0.0999,0,0.0813,0.0905,0,0.1005],"REAL_POWER_MULTIPLIER_B1":[45.292,41.928,41.727,0,40.269,41.81,0,43.458],"REAL_POWER_MULTIPLIER_A2":[0.08630063689870031,0.0946,0.1068,0,0.086,0.0967,0,0.1088],"REAL_POWER_MULTIPLIER_B2":[8.3927,9.2393,8.2852,0,8.301,6.7636,0,8.2842],"REAL_POWER_MULTIPLIER_A3":[0.0896001146881468,0.0991,0.1116,0,0.0967,0.1068,0,0.1169],"REAL_POWER_MULTIPLIER_B3":[-31.115,-33.777,-33.826,0,-59.513,-57.729,0,-41.333],"MAX_BATTERY_VOLTAGE":[27,29.5],"MIN_BATTERY_VOLTAGE":20}}

def valid_frame(p):
    return len(p)==25 and p[0] in PROFILES and p[24]==254 and sum(p[:23])%256==p[23]

def decode(p):
    if not valid_frame(p):
        raise ValueError('Invalid or unsupported APC frame')
    model=p[0]
    profile=PROFILES[model]
    if model==190:
        d=decode_190(p)
    else:
        flags=p[20]
        battery=int(bool(flags&32))
        charging=int(bool(flags&2))
        output_220v=int(bool(flags&1))
        relay=(p[6]&0x28)>>3
        def linear(key, raw, *indices):
            a=profile[key+'_A']
            b=profile[key+'_B']
            for index in indices:
                a,b=a[index],b[index]
            return a*raw+b
        vin=linear('INPUT_VOLTAGE_MULTIPLIER',p[2],output_220v)
        vbat=linear('BATTERY_VOLTAGE_MULTIPLIER',p[3])
        current=linear('OUTPUT_CURRENT_MULTIPLIER',p[5],battery)
        vout=linear('OUTPUT_VOLTAGE_MULTIPLIER',p[1],battery,relay)
        va=max(0,current*vout)
        raw=p[7]+256*p[8]
        # NUT chooses the calibration curve closest to apparent power;
        # ties select the later curve. Unsupported relay curves stay unknown.
        curves=[]
        for n in (1,2,3):
            a=profile['REAL_POWER_MULTIPLIER_A'+str(n)][relay]
            b=profile['REAL_POWER_MULTIPLIER_B'+str(n)][relay]
            if a==0 and b==0:
                continue
            estimate=profile['REAL_POWER_CURVE_SELECTOR_A'+str(n)][relay]*raw+profile['REAL_POWER_CURVE_SELECTOR_B'+str(n)][relay]
            curves.append((abs(estimate-va),-n,a*raw+b))
        watts=max(0,min(curves)[2]) if curves else None
        if watts is not None and watts>va:
            va,watts=watts,va
        if not flags&8:
            vout=watts=va=current=0
        low=profile['MIN_BATTERY_VOLTAGE']
        high=profile['MAX_BATTERY_VOLTAGE'][charging]
        charge=max(0,min(100,100*(vbat-low)/(high-low)))
        d=dict(status='BATERIA' if battery else 'REDE',vin=round(vin,1),
               vout=round(vout,1),vbat=round(vbat,2),charge=round(charge,1),
               watts=round(watts,1) if watts is not None else None,
               load=round(va/profile['NOMINAL_POWER']*100,1),
               current=round(current,3),va=round(va,1))
    d.update(model_id=model,model=profile['name'],nominal_va=profile['NOMINAL_POWER'])
    return d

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
def serial_loop():
    while True:
        try:
            with serial.Serial(find_port(),9600,timeout=1,exclusive=True) as s:
                buf=bytearray(); last=time.monotonic()
                while True:
                    buf.extend(s.read(256))
                    while len(buf)>=25:
                        p=buf[:25]
                        if valid_frame(p):
                            del buf[:25]; publish(decode(p)); last=time.monotonic()
                        else: del buf[0]
                    if time.monotonic()-last>8: raise RuntimeError('No valid packets')
        except (OSError,RuntimeError,serial.SerialException) as e:
            publish({'status':'OFFLINE'})
            print(str(e),flush=True); time.sleep(5)
# Optional NUT backend: upsc only, no upscmd/upsrw or USB access.
CONFIG=Path('/etc/apc-klipper/backend.json')
def nut_values(text):
    return dict(line.split(': ',1) for line in text.splitlines() if ': ' in line)

def decode_nut(v):
    flags=set(v.get('ups.status','').split())
    if 'OB' in flags: status='BATERIA'
    elif 'OL' in flags: status='REDE'
    else: return {'status':'OFFLINE'}
    def number(*keys):
        for key in keys:
            try:
                n=float(v[key])
                if math.isfinite(n) and n>=0: return n
            except (KeyError,ValueError,TypeError): pass
        return None
    capacity=number('ups.power.nominal')
    watts=number('ups.realpower')
    va=number('ups.power')
    load=number('ups.load')
    if load is None and va is not None and capacity:
        load=100*va/capacity
    charge=number('battery.charge')
    return dict(status=status,backend='nut',
                manufacturer=v.get('ups.mfr') or v.get('device.mfr') or 'UPS',
                model=v.get('ups.model') or v.get('device.model') or '',
                nominal_va=capacity if capacity else None,
                vin=number('input.voltage'),vout=number('output.voltage'),
                vbat=number('battery.voltage'),watts=watts,va=va,
                current=number('output.current'),load=load,
                charge=min(100,charge) if charge is not None else None)

def nut_target(cfg):
    target=cfg.get('ups','')
    if not isinstance(target,str) or not re.fullmatch(r'[A-Za-z0-9_.-]+(?:@[A-Za-z0-9_.-]+(?::[0-9]{1,5})?)?',target) or target.startswith('-'):
        raise RuntimeError('Invalid NUT UPS name; use name@localhost')
    return target

def nut_loop(cfg):
    target=nut_target(cfg)
    while True:
        try:
            result=subprocess.run(['/usr/bin/upsc',target],capture_output=True,text=True,timeout=4,check=True)
            publish(decode_nut(nut_values(result.stdout)))
        except (OSError,subprocess.SubprocessError,ValueError) as exc:
            publish({'status':'OFFLINE'})
            print('NUT query failed: '+str(exc),flush=True)
        time.sleep(2)

def main():
    cfg=json.loads(CONFIG.read_text()) if CONFIG.exists() else {'backend':'serial'}
    backend=cfg.get('backend','serial')
    if backend=='nut':
        nut_loop(cfg)
    elif backend=='serial':
        serial_loop()
    else:
        raise RuntimeError('Unknown backend')

if __name__=='__main__': main()
