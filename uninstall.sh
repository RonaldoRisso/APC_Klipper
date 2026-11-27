#!/usr/bin/env bash
set -euo pipefail
SITE="${MAINSAIL_NGINX_SITE:-/etc/nginx/sites-available/mainsail}"
sudo -v
backup=$(mktemp)
sudo cp "$SITE" "$backup"
sudo sed -i '\|include /etc/nginx/snippets/apc-klipper.conf; # APC_KLIPPER|d' "$SITE"
if ! sudo nginx -t || ! sudo systemctl reload nginx; then
    sudo cp "$backup" "$SITE"; sudo nginx -t && sudo systemctl reload nginx
    rm -f "$backup"; exit 1
fi
rm -f "$backup"
sudo systemctl disable --now apc-klipper-telegram.service apc-klipper.service
sudo rm -f /etc/systemd/system/apc-klipper.service /etc/systemd/system/apc-klipper-telegram.service /etc/nginx/snippets/apc-klipper.conf
sudo systemctl daemon-reload
sudo rm -rf /opt/apc-klipper
echo "Removido. Credenciais locais preservadas em /etc/apc-klipper."
