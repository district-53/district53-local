# District 53 – Hall of Tourneys

A medieval tournament web app (Flask) running on 5 VirtualBox VMs.
The whole environment is built and deployed by **Jenkins** with **Packer → Vagrant → Ansible**.

---

## Contents
1. [How it works](#1-how-it-works)
2. [Repository structure](#2-repository-structure)
3. [Requirements](#3-requirements)
4. [One-time setup](#4-one-time-setup)
5. [Start Jenkins](#5-start-jenkins)
6. [Connect your PC as a Jenkins agent](#6-connect-your-PC-as-a-jenkins-agent)
7. [Deploy everything with the pipelines](#7-deploy-everything-with-the-pipelines)
8. [Use the app](#8-use-the-app)
9. [Daily workflow](#9-daily-workflow)
10. [Useful commands](#10-useful-commands)
11. [Linters and secret scanning](#11-linters-and-secret-scanning)

---

## 1. How it works

```
 Your PC (Windows / Linux / Intel Mac)
 ├── VirtualBox, Vagrant, Packer, Java
 ├── Jenkins agent "host"  ◄──────────────┐  runs jobs 1 and 2 (they need VirtualBox)
 │                                         │
 └── VMs on the private network 192.168.56.0/24
     │
     ├── jenkins  .30  Jenkins controller ─┘  runs job 3 (Ansible over SSH)
     │
     ├── lb       .10  Nginx load balancer (port 80)
     ├── app1     .13  Flask app (gunicorn :8000)
     ├── app2     .14  Flask app (gunicorn :8000)
     ├── db       .11  PostgreSQL (:5432) + SeaweedFS S3 (:8333)
     └── consul   .12  Consul server (UI :8500)
```

| Step | Jenkins job | Tool    | Runs on        | Result                                              |
|------|-------------|---------|----------------|-----------------------------------------------------|
| 1    | `packer`    | Packer  | PC agent   | Vagrant boxes `district53/base`, `lb`, `app`, `db`  |
| 2    | `infra`     | Vagrant | PC agent   | 5 empty VMs created from the boxes                  |
| 3    | `config`    | Ansible | Jenkins VM     | VMs configured, app deployed and running            |

---

## 2. Repository structure

```
district53-project/
├── app/                          Flask app
│   ├── app.py                    create_app()
│   ├── models/ repositories/ services/ routes/
│   ├── templates/ static/
│   ├── data/                     seed: houses, knights, nobles, items + images
│   └── requirements.txt
│
├── infra/
│   ├── packer/                   step 1: box templates (*.pkr.hcl), scripts/, keys/ansible.pub
│   ├── vms/Vagrantfile           step 2: lb, db, consul, app1, app2 (no provisioning)
│   ├── ansible/                  step 3: site.yml, inventory.ini, roles/, group_vars/ (vault)
│   ├── jenkins/                  the Jenkins VM
│   │   ├── Vagrantfile
│   │   ├── ansible/              installs Jenkins, plugins, JCasC config
│   │   └── pipelines/            packer / infra / config Jenkinsfiles
│   └── secrets/                  YOUR local secrets (gitignored, you create it)
│
└── .github/                      linters workflow, pre-commit config
```

---

## 3. Requirements

### Software (on your pc)

| Tool       | Version     | Install (Windows)                                  | Check              |
|------------|-------------|----------------------------------------------------|--------------------|
| VirtualBox | 7.0+        | https://www.virtualbox.org/wiki/Downloads          | `VBoxManage --version` |
| Vagrant    | 2.4+        | `winget install Hashicorp.Vagrant`                 | `vagrant --version` |
| Packer     | 1.11+       | `winget install HashiCorp.Packer`                  | `packer version`   |
| Java       | 21          | `winget install EclipseAdoptium.Temurin.21.JRE`    | `java -version`    |
| Git        | any         | `winget install Git.Git`                           | `git --version`    |
| OpenSSH    | any         | built into Windows 10/11                           | `ssh -V`           |

**Linux (Ubuntu/Debian):**
```bash
sudo apt update && sudo apt install -y virtualbox openjdk-21-jre-headless git openssh-client curl
# Vagrant and Packer from the HashiCorp repo
wget -O- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp.gpg
echo "deb [signed-by=/usr/share/keyrings/hashicorp.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install -y vagrant packer
```

**macOS:**
```bash
brew install --cask virtualbox temurin@21
brew tap hashicorp/tap
brew install hashicorp/tap/vagrant hashicorp/tap/packer git
```

### Hardware
- **RAM:** 16 GB or more (Jenkins 4 GB + 5 VMs ≈ 7 GB).
- **Disk:** ~40 GB free (ISO, boxes, VMs).
- **CPU virtualization** (VT-x / AMD-V) enabled in BIOS.

---

## 4. One-time setup

All commands are run from the **repository root** unless said otherwise.

### 4.1 Clone the repo
Same on every OS:
```bash
git clone https://github.com/district-53/district53-project.git
cd district53-project
```

### 4.2 Create the Ansible SSH key
Packer bakes the **public** key into every box. Jenkins uses the **private** key to run Ansible.

Creating a new pair (only for a fresh setup – then commit the new `.pub` and rebuild all boxes):
**PowerShell:**
```powershell
New-Item -ItemType Directory -Force infra\packer\keys
ssh-keygen -t ed25519 -f infra\packer\keys\ansible -C "ansible@vagrant"
```
When it asks for a passphrase, **press Enter twice** (no passphrase).

**Linux/macOS:**
```bash
mkdir -p infra/packer/keys
ssh-keygen -t ed25519 -f infra/packer/keys/ansible -C "ansible@vagrant" -N ""
chmod 600 infra/packer/keys/ansible
```

### 4.3 Create the local secrets
Jenkins reads three files from `infra/secrets/` (gitignored, never commit them).

**PowerShell:**
```powershell
New-Item -ItemType Directory -Force infra\secrets
Set-Content infra\secrets\jenkins_admin_password -Value "choose-a-password" -Encoding ascii -NoNewline
Set-Content infra\secrets\vault_password         -Value "TEAM-VAULT-PASSWORD" -Encoding ascii -NoNewline
Copy-Item   infra\packer\keys\ansible infra\secrets\ansible_key
```

**Linux/macOS:**
```bash
mkdir -p infra/secrets
printf '%s' 'choose-a-password'   > infra/secrets/jenkins_admin_password
printf '%s' 'TEAM-VAULT-PASSWORD' > infra/secrets/vault_password
cp infra/packer/keys/ansible infra/secrets/ansible_key
chmod 600 infra/secrets/*
```

| File                      | What it is                                                         |
|---------------------------|--------------------------------------------------------------------|
| `jenkins_admin_password`  | password for the `admin` user in Jenkins (your choice)             |
| `vault_password`          | team password that decrypts `infra/ansible/group_vars/all/vault.yml` – ask the team |
| `ansible_key`             | the private Ansible key (copy of `infra/packer/keys/ansible`)      |


### 4.4 Build the base box by hand (first time only)
The Jenkins VM is built from `district53/base`, and that box is normally built by the `packer` job –
which runs in Jenkins. So the very first base box is built manually (20–40 min, downloads the Ubuntu ISO):

**PowerShell:**
```powershell
cd infra\packer
packer init .
packer build base.pkr.hcl
vagrant box add --name district53/base output\d53-base\d53-base-v1.box
vagrant box list
cd ..\..
```

**Linux/macOS:**
```bash
cd infra/packer
packer init .
packer build base.pkr.hcl
vagrant box add --name district53/base output/d53-base/d53-base-v1.box
vagrant box list
cd ../..
```
`vagrant box list` must show `district53/base`.

---

## 5. Start Jenkins

**PowerShell:**
```powershell
cd infra\jenkins
vagrant up
cd ..\..
```

**Linux/macOS:**
```bash
cd infra/jenkins
vagrant up
cd ../..
```
Vagrant creates the VM (`192.168.56.30`) and Ansible installs Java, git, Ansible, Jenkins, the plugins,
and applies **Configuration as Code** (JCasC):
- admin user (password from `infra/secrets/jenkins_admin_password`)
- credentials `ansible-ssh-key` and `ansible-vault-pass`
- the agent node `host`
- the jobs `packer`, `infra`, `config` (read from the `main` branch)

Open **http://192.168.56.30:8080** and log in as `admin`.

Changed something in `infra/jenkins/ansible/` or a secret? Apply it with
`vagrant provision` from the `infra/jenkins` folder (same on every OS).

---

## 6. Connect your PC as a Jenkins agent

The `packer` and `infra` jobs run on the agent called **host** – your PC.

1. In Jenkins: **Manage Jenkins → Nodes → host**. The page shows the agent command with a secret.
2. Open a **new** terminal (so it sees `packer` and `vagrant` in `PATH`) and run:

   **PowerShell:**
   ```powershell
   New-Item -ItemType Directory -Force C:\jenkins-agent
   cd C:\jenkins-agent
   curl.exe -sO http://192.168.56.30:8080/jnlpJars/agent.jar
   java -jar agent.jar -url http://192.168.56.30:8080/ -secret <SECRET_FROM_THE_PAGE> -name host -webSocket -workDir "C:\jenkins-agent"
   ```

   **Linux/macOS:**
   ```bash
   mkdir -p ~/jenkins-agent && cd ~/jenkins-agent
   curl -sO http://192.168.56.30:8080/jnlpJars/agent.jar
   java -jar agent.jar -url http://192.168.56.30:8080/ -secret <SECRET_FROM_THE_PAGE> -name host -webSocket -workDir "$HOME/jenkins-agent"
   ```
3. Wait for `INFO: Connected`. **Keep this window open** – closing it disconnects the agent.

> ⚠️ **Linux/macOS agent:** the `packer` and `infra` pipelines use `bat(...)` (Windows commands) and the
> `host` node's folder is `C:\jenkins-agent` in `infra/jenkins/ansible/templates/jenkins.yaml.j2`.
> On a Linux/macOS agent, change `remoteFS` to your folder (e.g. `/home/<you>/jenkins-agent`) and
> replace `bat(` with `sh(` in `infra/jenkins/pipelines/packer.Jenkinsfile` and `infra.Jenkinsfile`
> (backslash paths like `output\\d53-db\\package.box` become `output/d53-db/package.box`).

In Jenkins, `host` is no longer marked *offline*.

---

## 7. Deploy everything with the pipelines

> The first run of each job only loads its parameters and may finish immediately.
> After that, use **Build with Parameters**.

### 7.1 `packer` – build the boxes
1. Tick **db**, **app**, **lb** (leave **base** unticked – you built it in 4.4), action **validate** → Build.
2. When it passes, run again with action **build**.

Check on your PC: `vagrant box list` shows `district53/base`, `district53/app`, `district53/db`, `district53/lb`.

Tick **base** only when `base.pkr.hcl` or its scripts change – it rebuilds from the ISO.

### 7.2 `infra` – create the VMs
Tick **all VMs**, action **up** → Build.
VirtualBox now shows `d53-lb`, `d53-db`, `d53-consul`, `d53-app1`, `d53-app2`.

| Action    | What it does                                        |
|-----------|-----------------------------------------------------|
| `up`      | create (if missing) and start the selected VMs      |
| `reload`  | restart the selected VMs                            |
| `halt`    | stop them (data is kept)                            |
| `destroy` | delete them (⚠️ `db` = all data is lost)            |

### 7.3 `config` – configure the VMs and deploy the app
Build. The job runs 3 stages:

| Stage  | What it does                                                    |
|--------|-----------------------------------------------------------------|
| Syntax | `ansible-playbook site.yml --syntax-check`                      |
| Ping   | checks SSH to all 5 VMs with the Ansible key                    |
| Run    | applies all roles: common, consul, db, seaweedfs, apps, lb      |

What the roles do:

| Role               | VMs     | Does                                                                |
|--------------------|---------|---------------------------------------------------------------------|
| `common`           | all     | SSH hardening, firewall (ssh only, deny the rest)                   |
| `set_up_consul`    | all     | Consul server on `consul`, client everywhere else                   |
| `set_up_db`        | db      | PostgreSQL config, `hall` database and user, access only from apps  |
| `set_up_seaweedfs` | db      | SeaweedFS + S3 API for pictures, access only from apps              |
| `set_up_apps`      | app1/2  | copies `app/`, venv, `app.env`, systemd `hall` service, first seed  |
| `set_up_lb`        | lb      | Nginx `least_conn` to app1/app2, port 80                            |

Each role opens only its own ports in the firewall.
Run `config` a second time: every host should show **`changed=0`** (idempotent).

---

## 8. Use the app

Open **http://192.168.56.10**.

### Seed accounts
The password is the **last word of the name, lowercase**.

| User              | Role   | Password     |
|-------------------|--------|--------------|
| Jon Snow          | knight | `snow`       |
| Jaime Lannister   | knight | `lannister`  |
| Brienne Tarth     | knight | `tarth`      |
| Duncan the Tall   | knight | `tall`       |
| Loras Tyrell      | knight | `tyrell`     |
| Ned Stark         | noble  | `stark`      |
| Cersei Lannister  | noble  | `lannister`  |
| Olenna Tyrell     | noble  | `tyrell`     |

(more knights in `app/data/add_data.py`)

### What to try
- **Book** – houses, knights and nobles; live search.
- **⚔ Armory** (knights) – equip items, see base vs total stats.
- **Challenge** a knight from another house (joust / melee / archery) → the opponent opens it from **✉ Inbox** → **Accept and fight**.
  Duels use D&D-style dice: d20 + stat modifier, best of 3, natural 20 wins, natural 1 loses.
- **Tourneys** – nobles create tournaments, knights join.
- **Sign up** a new knight with a portrait (tests lb, app, db and S3 at once).

---

## 9. Daily workflow

### Normal way (through Jenkins)
1. Create a branch `D53-<ticket>-<name>`, commit, open a PR, merge into `main`.
2. Run the **`config`** job: the app role copies the new code from `main` and restarts the app.
3. If the seed data changed (new houses, items…), run the seed once (see [Useful commands](#10-useful-commands)).

### Quick local test (no GitHub, no Jenkins)
Copy your local `app/` folder to both app VMs and restart the app.

**PowerShell** – `1.ps1` (in the repo):
```powershell
.\1.ps1
```

**Linux/macOS** – save as `deploy-local.sh` and run `bash deploy-local.sh`:
```bash
#!/usr/bin/env bash
set -e
KEY=infra/secrets/ansible_key
for ip in 192.168.56.13 192.168.56.14; do
  echo "== $ip"
  ssh -i "$KEY" ansible@"$ip" "rm -rf /tmp/app"
  scp -q -r -i "$KEY" app ansible@"$ip":/tmp/
  ssh -i "$KEY" ansible@"$ip" "sudo cp -r /tmp/app/. /opt/hall/ && sudo chown -R root:hall /opt/hall && sudo chmod -R u=rwX,go=rX /opt/hall && sudo systemctl restart hall && systemctl is-active hall"
done
```
The next `config` run overwrites it with the code from `main`.
If PowerShell blocks scripts: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### Database changes
There is no Flask-Migrate yet: `db.create_all()` creates **new tables** but never changes existing ones.
For a new column, either run `ALTER TABLE ...` on the db VM, or recreate the db VM
(`infra` → destroy + up `db`, then `config`).

---

## 10. Useful commands

All from the repo root. Set a short variable for the Ansible key first, then the commands below
work the same in both shells:

| PowerShell | Linux/macOS |
|------------|-------------|
| `$k = "infra\secrets\ansible_key"` | `k=infra/secrets/ansible_key` |

In bash write `$k` the same way (`ssh -i $k ...`).

| Task                         | Command |
|------------------------------|---------|
| SSH to a VM                  | `ssh -i $k ansible@192.168.56.13` |
| App logs (app1)              | `ssh -i $k ansible@192.168.56.13 "sudo journalctl -u hall -n 50 --no-pager"` |
| Restart the app              | `ssh -i $k ansible@192.168.56.13 "sudo systemctl restart hall"` |
| Run the seed                 | `ssh -i $k ansible@192.168.56.13 "cd /opt/hall && sudo -u hall /opt/venv/bin/flask --app app seed"` |
| Consul cluster               | `ssh -i $k ansible@192.168.56.12 "consul members"` |
| Consul UI                    | http://192.168.56.12:8500 |
| SQL on the database          | `ssh -i $k ansible@192.168.56.11 "sudo -u postgres psql -d hall -c 'SELECT id, username, role FROM users;'"` |
| Firewall of a VM             | `ssh -i $k ansible@192.168.56.11 "sudo ufw status"` |
| All Vagrant VMs on PC    | `vagrant global-status` |
| Edit the vault               | on any Linux machine with Ansible (e.g. the Jenkins VM or WSL): `ansible-vault edit infra/ansible/group_vars/all/vault.yml` |

> The project VMs were created by the agent from its workspace
> (`C:\jenkins-agent\workspace\infra\infra\vms` on Windows, `~/jenkins-agent/workspace/infra/infra/vms` on Linux/macOS).
> `vagrant ssh app1` in **your** `infra\vms` folder says "VM must be created" – use plain `ssh` as above,
> or run Vagrant from the agent's folder. **Don't** run `vagrant up` in your own `infra\vms`
> (it would try to create a second set of VMs with the same IPs).

---

## 11. Linters and secret scanning

### GitHub Actions
(Commands below work in PowerShell and bash.)
Every push and PR runs **super-linter** (`.github/workflows/linter.yml`): Ruff (Python), yamllint,
shellcheck, ansible-lint, groovy-lint, actionlint and gitleaks. Run Ruff locally before pushing:
```powershell
pip install ruff
ruff check ./app
ruff check --fix ./app      # auto-fix import order, unused imports
```
Imports marked `# noqa: F401` (`import models` in `app.py` and `cli.py`) must stay – they register the models.

### pre-commit (gitleaks before every commit)
Install once (Python 3.9+):

**PowerShell:**
```powershell
py -m pip install pre-commit
pre-commit install -c .github/.pre-commit-config.yaml
```

**Linux/macOS:**
```bash
pip3 install --user pre-commit
pre-commit install -c .github/.pre-commit-config.yaml
```
If gitleaks finds a secret, the commit is refused: move the secret to `infra/secrets/` or the vault.
For a false alarm, add `# gitleaks:allow` at the end of the line.
