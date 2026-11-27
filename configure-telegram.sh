#!/usr/bin/env bash
set -euo pipefail
sudo python3 - "${APC_LANGUAGE:-}" <<'PY'
import getpass,json,os,re,tempfile,sys
from pathlib import Path
# /dev/tty allows interactive input despite the script being supplied by stdin.
language=sys.argv[1]
if language not in ('en','pt'):
    with open('/dev/tty','w') as out:
        out.write('Language / Idioma [en/pt, default en]: '); out.flush()
        with open('/dev/tty','r') as inp:
            language=inp.readline().strip().lower() or 'en'
if language not in ('en','pt'): raise SystemExit('Invalid language / Idioma inválido')
token=getpass.getpass('Bot Token: ').strip()
with open('/dev/tty','w') as out:
    out.write('Chat ID: '); out.flush()
    with open('/dev/tty','r') as inp:
        chat=inp.readline().strip()
if not re.fullmatch(r'\d+:[A-Za-z0-9_-]+',token) or not re.fullmatch(r'-?\d+',chat):
    raise SystemExit('Token ou Chat ID inválido' if language=='pt' else 'Invalid token or chat ID')
p=Path('/etc/apc-klipper/telegram.json')
fd,tmp=tempfile.mkstemp(dir=p.parent)
with os.fdopen(fd,'w') as f: json.dump(dict(enabled=True,token=token,chat_id=chat,language=language),f)
import grp
os.chown(tmp,0,grp.getgrnam('apc-klipper').gr_gid)
os.chmod(tmp,0o640)
os.replace(tmp,p)
PY
sudo systemctl enable apc-klipper-telegram.service
sudo systemctl restart apc-klipper-telegram.service
sudo -u apc-klipper /usr/bin/python3 /opt/apc-klipper/telegram_notify.py --test
