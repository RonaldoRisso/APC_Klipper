#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
if [[ $EUID == 0 ]]; then echo "Execute como usuario normal (sudo sera solicitado)."; exit 1; fi
SITE="${MAINSAIL_NGINX_SITE:-/etc/nginx/sites-available/mainsail}"
INC=/etc/nginx/snippets/apc-klipper.conf
MARK='    include /etc/nginx/snippets/apc-klipper.conf; # APC_KLIPPER'
[[ -f "$SITE" ]] || { echo "Mainsail nginx site not found"; exit 1; }
NGINX_BUILD=$(sudo nginx -V 2>&1)
[[ "$NGINX_BUILD" == *--with-http_sub_module* ]] || { echo "Nginx sem sub_filter"; exit 1; }
sudo nginx -t
sudo -v
if systemctl cat apc-voron.service >/dev/null 2>&1 || systemctl is-active --quiet apc-monitor.service; then
    echo "Another APC monitor is installed/running. Remove or stop it manually before installing APC_Klipper."
    exit 1
fi
if ! /usr/bin/python3 -c 'import serial' 2>/dev/null; then
    sudo apt-get install -y python3-serial
fi
if ! id apc-klipper >/dev/null 2>&1; then
    sudo useradd --system --no-create-home --shell /usr/sbin/nologin apc-klipper
fi
sudo install -d -m 0755 /opt/apc-klipper/web /etc/nginx/snippets
sudo install -m 0644 monitor.py telegram_notify.py /opt/apc-klipper/
sudo install -m 0644 web/panel.js /opt/apc-klipper/web/
sudo install -m 0644 systemd/*.service /etc/systemd/system/
sudo install -d -m 0750 -o root -g apc-klipper /etc/apc-klipper
backup=$(mktemp)
sudo cp "$SITE" "$backup"
oldinc=$(mktemp)
hadinc=0
if sudo test -f "$INC"; then sudo cp "$INC" "$oldinc"; hadinc=1; fi
rollback() {
    sudo cp "$backup" "$SITE"
    if [[ "$hadinc" == 1 ]]; then sudo cp "$oldinc" "$INC"; else sudo rm -f "$INC"; fi
    rm -f "$backup" "$oldinc"
}
sudo install -m 0644 nginx/apc-klipper.conf "$INC"
if ! grep -Fq "$MARK" "$SITE"; then
    if ! sudo python3 - "$SITE" "$MARK" <<'PY'
from pathlib import Path
import sys,re
p=Path(sys.argv[1]); s=p.read_text()
if len(re.findall(r'^\s*server\s*\{',s,re.M))!=1: raise SystemExit("Expected one nginx server block")
s=re.sub(r'^(\s*server\s*\{)',lambda m:m.group(1)+'\n'+sys.argv[2],s,count=1,flags=re.M)
p.write_text(s)
PY
    then rollback; exit 1; fi
fi
if ! sudo nginx -t || ! sudo systemctl reload nginx; then rollback; sudo nginx -t && sudo systemctl reload nginx; exit 1; fi
rm -f "$backup" "$oldinc"
sudo systemctl daemon-reload
sudo systemctl enable apc-klipper.service
sudo systemctl restart apc-klipper.service
if sudo test -f /etc/apc-klipper/telegram.json; then
    sudo systemctl enable apc-klipper-telegram.service
    sudo systemctl restart apc-klipper-telegram.service
else
    read -r -p "Configurar Telegram agora? [s/N] " answer
    if [[ "$answer" =~ ^[sSyY]$ ]]; then bash ./configure-telegram.sh; fi
fi
echo "APC Klipper instalado. Atualize o navegador do Mainsail (Ctrl+F5)."
echo "Telemetria: http://IP-DA-IMPRESSORA/apc-klipper/status.json"
