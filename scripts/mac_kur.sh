#!/bin/bash
# GitHub'dan tjk.org'a ulaşılamazsa yedek: işleri Mac'te launchd ile çalıştırır (ücretsiz).
# Kullanım: bash scripts/mac_kur.sh   (repo klasöründe)
set -e
DIR="$(cd "$(dirname "$0")/.." && pwd)"
python3 -m venv "$DIR/.venv" && "$DIR/.venv/bin/pip" install -q -r "$DIR/requirements.txt"
(cd "$DIR/engine" && "$DIR/.venv/bin/python" build.py)
mk() { # ad saat dakika iş
cat > ~/Library/LaunchAgents/com.atyarisi.$1.plist <<PL
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>Label</key><string>com.atyarisi.$1</string>
<key>ProgramArguments</key><array><string>/bin/bash</string><string>-lc</string>
<string>cd "$DIR" && set -a && [ -f .env ] && . ./.env; set +a; .venv/bin/python -m app.cli $4 >> data/launchd.log 2>&1 && git add data site/data engine/yil.txt && git commit -qm "$4 mac" && git push -q || true</string></array>
<key>StartCalendarInterval</key>$2</dict></plist>
PL
launchctl unload ~/Library/LaunchAgents/com.atyarisi.$1.plist 2>/dev/null || true
launchctl load ~/Library/LaunchAgents/com.atyarisi.$1.plist
}
mkdir -p "$DIR/data"
mk sabah '<array><dict><key>Hour</key><integer>10</integer><key>Minute</key><integer>30</integer></dict><dict><key>Hour</key><integer>12</integer><key>Minute</key><integer>5</integer></dict></array>' x sabah
T='<array>'; for h in 12 13 14 15 16 17 18 19 20 21 22; do T="$T<dict><key>Hour</key><integer>$h</integer><key>Minute</key><integer>10</integer></dict>"; done; T="$T</array>"
mk tazele "$T" x tazele
mk aksam '<dict><key>Hour</key><integer>23</integer><key>Minute</key><integer>40</integer></dict>' x aksam
mk isabet '<dict><key>Hour</key><integer>0</integer><key>Minute</key><integer>40</integer></dict>' x isabet-bildir
echo "Kuruldu. Kayıt: $DIR/data/launchd.log  ·  Kaldırmak için: launchctl unload ~/Library/LaunchAgents/com.atyarisi.*.plist"
