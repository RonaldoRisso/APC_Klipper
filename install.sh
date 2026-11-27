#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
if [[ $EUID == 0 ]]; then echo "Run as a regular user / Execute como usuário normal."; exit 1; fi
APC_LANGUAGE="${APC_LANGUAGE:-}"
if [[ -z "$APC_LANGUAGE" ]]; then
    read -r -p "Language / Idioma [en/pt, default en]: " APC_LANGUAGE
    APC_LANGUAGE="${APC_LANGUAGE:-en}"
fi
case "$APC_LANGUAGE" in en|pt) ;; *) echo "Invalid language / Idioma inválido"; exit 1;; esac
export APC_LANGUAGE
msg() { if [[ "$APC_LANGUAGE" == pt ]]; then printf '%s' "$2"; else printf '%s' "$1"; fi; }
SITE="${MAINSAIL_NGINX_SITE:-/etc/nginx/sites-available/mainsail}"
INC=/etc/nginx/snippets/apc-klipper.conf
MARK='    include /etc/nginx/snippets/apc-klipper.conf; # APC_KLIPPER'
[[ -f "$SITE" ]] || { echo "$(msg "Mainsail nginx site not found" "Configuração Nginx do Mainsail não encontrada")"; exit 1; }
NGINX_BUILD=$(sudo nginx -V 2>&1)
[[ "$NGINX_BUILD" == *--with-http_sub_module* ]] || { echo "$(msg "Nginx lacks sub_filter" "Nginx sem sub_filter")"; exit 1; }
sudo nginx -t
sudo -v
if systemctl cat apc-voron.service >/dev/null 2>&1 || systemctl is-active --quiet apc-monitor.service; then
    echo "$(msg "Another APC monitor is installed/running. Remove or stop it manually before installing APC_Klipper." "Outro monitor APC está instalado ou ativo. Remova ou pare manualmente antes de instalar o APC_Klipper.")"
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
sudo install -m 0755 configure-backend.sh /opt/apc-klipper/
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
    read -r -p "$(msg "Configure Telegram now? [y/N] " "Configurar Telegram agora? [s/N] ")" answer
    if [[ "$answer" =~ ^[sSyY]$ ]]; then bash ./configure-telegram.sh; fi
fi
echo "$(msg "APC Klipper installed. Refresh Mainsail (Ctrl+F5)." "APC Klipper instalado. Atualize o navegador do Mainsail (Ctrl+F5).")"
echo "$(msg "Telemetry: http://PRINTER-IP/apc-klipper/status.json" "Telemetria: http://IP-DA-IMPRESSORA/apc-klipper/status.json")"
