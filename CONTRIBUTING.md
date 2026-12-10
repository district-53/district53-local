# Working with app-local and app-cloud

**app-local owns the code, app-cloud owns where it runs.**
The only link between them: the `config` job clones district53-local (`APP_BRANCH`, default `main`) and deploys it.

## 1. Setup (once)
    mkdir district53 && cd district53
    git clone https://github.com/district-53/district53-local.git
    git clone https://github.com/district-53/district53-cloud.git
    pip install pre-commit
    cd district53-local && pre-commit install && cd ..
    cd district53-cloud && pre-commit install && cd ..

pre-commit then runs gitleaks, ruff, yamllint and other checks on every commit.
Run it on all files once: `pre-commit run --all-files`.

VS Code: File -> Add Folder to Workspace (both repos) -> Save Workspace As
district53.code-workspace, saved OUTSIDE both repos.

## 2. Which repo?
| Change                                                          | Repo      |
|-----------------------------------------------------------------|-----------|
| Flask code, templates, models, seed data, requirements.txt      | district53-local |
| Vagrant, VirtualBox Packer boxes, local Jenkins                 | district53-local |
| Terraform, AMIs, AWS Jenkins, AWS inventory, Consul on AWS      | district53-cloud |
| Ansible role bug fix                                            | both (see 5) |

## 3. Daily flow
1. Take a Jira ticket, then branch: `D53-<n>-short-name`
2. Commit messages start with the key: `D53-81 add item prices`
3. Open a PR -> 1 approval + green Lint and Security -> squash merge


## 4. Tickets that touch both repos
- One Jira ticket, the SAME branch key in both repos.
- Link the PRs to each other: "Needs district-53/district53-cloud#12".
- Never merge an app change that breaks on AWS (e.g. a new required env
  var) before district53-cloud provides it.

## 5. Model changes (new column or table)
There are no migrations yet: `db.create_all()` never changes an existing table.
Put the SQL for dev in the PR's "How to test", for example:

    ALTER TABLE battles ADD COLUMN IF NOT EXISTS gold_reward integer NOT NULL DEFAULT 0;
