#!/usr/bin/env bash
set -euo pipefail
sudo python3 - <<'PY'
import getpass,json,os,re,tempfile
from pathlib import Path
# /dev/tty allows interactive input despite the script being supplied by stdin.
token=getpass.getpass('Bot Token: ').strip()
with open('/dev/tty','w') as out:
    out.write('Chat ID: '); out.flush()
    with open('/dev/tty','r') as inp:
        chat=inp.readline().strip()
if not re.fullmatch(r'\d+:[A-Za-z0-9_-]+',token) or not re.fullmatch(r'-?\d+',chat):
    raise SystemExit('Token ou Chat ID invalido')
p=Path('/etc/apc-klipper/telegram.json')
fd,tmp=tempfile.mkstemp(dir=p.parent)
with os.fdopen(fd,'w') as f: json.dump(dict(enabled=True,token=token,chat_id=chat),f)
import grp
os.chown(tmp,0,grp.getgrnam('apc-klipper').gr_gid)
os.chmod(tmp,0o640)
os.replace(tmp,p)
PY
sudo systemctl enable apc-klipper-telegram.service
sudo systemctl restart apc-klipper-telegram.service
sudo -u apc-klipper /usr/bin/python3 /opt/apc-klipper/telegram_notify.py --test
