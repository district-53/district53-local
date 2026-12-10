#!/usr/bin/env bash
set -e
KEY=infra/secrets/ansible_key
for ip in 192.168.56.13 192.168.56.14; do
  echo "== $ip"
  ssh -i "$KEY" ansible@"$ip" "rm -rf /tmp/app"
  scp -q -r -i "$KEY" app ansible@"$ip":/tmp/
  ssh -i "$KEY" ansible@"$ip" "sudo cp -r /tmp/app/. /opt/hall/ && sudo chown -R root:hall /opt/hall && sudo chmod -R u=rwX,go=rX /opt/hall && sudo systemctl restart hall && systemctl is-active hall"
done
