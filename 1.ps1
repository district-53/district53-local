# Copy the local app/ folder to both app VMs and restart the app (no GitHub, no Jenkins)
$key = "infra\secrets\ansible_key"
$apps = "192.168.56.13", "192.168.56.14"

foreach ($ip in $apps) {
    Write-Host "== $ip"
    ssh -i $key ansible@$ip "rm -rf /tmp/app"
    scp -q -r -i $key app "ansible@${ip}:/tmp/"
    ssh -i $key ansible@$ip "sudo cp -r /tmp/app/. /opt/hall/ && sudo chown -R root:hall /opt/hall && sudo chmod -R u=rwX,go=rX /opt/hall && sudo systemctl restart hall && systemctl is-active hall"
}
