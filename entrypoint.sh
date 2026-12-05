#!/bin/sh
set -e
: "${XRAY_UUID:?missing XRAY_UUID}"
: "${XRAY_PATH:?missing XRAY_PATH}"
cat > /tmp/xray.json <<EOF
{
  "log": { "loglevel": "warning" },
  "inbounds": [
    {
      "listen": "127.0.0.1",
      "port": 10000,
      "protocol": "vless",
      "settings": {
        "clients": [ { "id": "${XRAY_UUID}" } ],
        "decryption": "none"
      },
      "streamSettings": {
        "network": "ws",
        "wsSettings": { "path": "${XRAY_PATH}" }
      }
    }
  ],
  "outbounds": [ { "protocol": "freedom", "tag": "direct" } ]
}
EOF
/usr/local/bin/xray run -c /tmp/xray.json &
exec python3 /srv/mux.py
