# District 53 – Hall of Tourneys

A medieval tournament web app (Flask): houses, knights and nobles, D&D-style duels, tournaments, gold and a shop.

Live on AWS: **https://district53.pp.ua**

This repo is the **app code** and a **local stack** to run it on your PC.
The AWS infrastructure (Terraform, Packer, Ansible, Jenkins) lives in
[district53-cloud](https://github.com/district-53/district53-cloud).

## What's in the repo

| Folder | What it is | README |
|---|---|---|
| `app/` | the Flask app: models, repositories, services, routes, templates, tests | [app](app/README.md) |
| `infra/` | the local stack: 5 VirtualBox VMs built by Packer, Vagrant, Ansible and a local Jenkins | [infra](infra/README.md) |
| `scripts/` | `deploy-local.ps1` / `.sh`: copy your `app/` to the local app VMs | |
| `.github/` | linters, Security scans, Dependabot, PR template | |

## Run it

| Where | How |
|---|---|
| Only the app, on your PC (fastest) | [app/README.md → Run locally](app/README.md#run-locally) |
| The full local stack (5 VMs, http://192.168.56.10) | [infra/README.md](infra/README.md) |
| AWS | the `config` job in district53-cloud deploys `main` (or any branch with `APP_BRANCH`) |

## Seed accounts and what to try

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

## Checks on every PR

| Workflow | Checks |
|---|---|
| `Lint` (super-linter) | ruff, yamllint, shellcheck, ansible-lint, groovy-lint, actionlint, gitleaks |
| `Security` | pip-audit (report), Trivy on `requirements.txt` (HIGH/CRITICAL fail), Bandit (HIGH fails) |
| Dependabot | weekly PRs for Python packages and GitHub Actions |

Run the same checks before you commit: `pip install pre-commit && pre-commit install` (once),
then they run on every commit. `pre-commit run --all-files` checks everything.

## Contributing

Branches, commits, PRs: [CONTRIBUTING.md](CONTRIBUTING.md).
