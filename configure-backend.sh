#!/usr/bin/env bash
set -euo pipefail
mode="${1:-}"
target="${2:-}"
case "$mode" in
    serial) target='' ;;
    nut)
        if [[ -z "$target" ]]; then read -r -p "NUT UPS name (e.g. ups@localhost): " target; fi
        if ! command -v upsc >/dev/null; then
            echo "Install nut-client first: sudo apt-get install nut-client"; exit 1
        fi
        [[ "$target" =~ ^[A-Za-z0-9_.-]+(@[A-Za-z0-9_.-]+(:[0-9]{1,5})?)?$ && "$target" != -* ]] || { echo "Invalid NUT target"; exit 1; }
        timeout 6 upsc "$target" >/dev/null
        ;;
    *) echo "Usage: bash configure-backend.sh serial | nut ups@localhost"; exit 1 ;;
esac
sudo python3 - "$mode" "$target" <<'PY'
import json, os, sys, tempfile
from pathlib import Path
p=Path('/etc/apc-klipper/backend.json')
fd,tmp=tempfile.mkstemp(dir=p.parent)
with os.fdopen(fd,'w') as f: json.dump({'backend':sys.argv[1],'ups':sys.argv[2]},f)
os.chmod(tmp,0o644)
os.replace(tmp,p)
PY
sudo systemctl restart apc-klipper.service
echo "Backend: $mode"
