# Ansible Infrastructure Lab

A hands-on Ansible lab on QEMU/KVM with libvirt. Two Ubuntu Nginx servers and a Windows Server IIS host serve static pages behind an Ubuntu HAProxy load balancer. Each page shows the backend's inventory name so you can see which server handled a request.

## Infrastructure

| Node | Inventory group | Purpose |
|---|---|---|
| Control node | | Runs Ansible and checks backend HTTP responses |
| `repo-01` | Outside the current inventory | Has internet access and will publish an internal APT repository for the offline Ubuntu hosts |
| `web-01`, `web-02` | `linux_web` under `web` | Serve the static site with Nginx |
| `win-01` | `windows` under `web` | Serves the static site with IIS |
| `lb-01` | `loadbalancers` | Listens on port 80 and sends requests round-robin to healthy backends |
| `db-01` | `db` | Reserved for the planned PostgreSQL deployment |

## Network and package access

The managed workload VMs are offline but reachable on the lab network. `repo-01` has internet access and will fetch upstream packages and their dependencies, then publish them through an internal APT repository reachable from `web-01`, `web-02`, `lb-01`, and `db-01`. The APT repository serves Ubuntu hosts. Windows and the control node's Python and Ansible dependencies have separate setup steps.

Repository publishing and client APT configuration are pending. Before deploying to the offline Ubuntu hosts, configure their enabled APT sources to use the internal repository and verify that `apt update` succeeds. The Linux roles need the baseline tools (`curl`, `htop`, and `tree`), Nginx, and HAProxy, along with their dependencies, for the target Ubuntu releases and architectures.

## Set up the control node

Run commands from the repository root so Ansible picks up the default inventory in [ansible.cfg](ansible.cfg). Use Python 3.12 and install the pinned runtime dependencies, including `ansible-core`, `pywinrm`, and `requests`. [requirements.txt](requirements.txt)

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --require-hashes -r requirements.txt
```

Install the pinned `ansible.windows` collection separately from Ansible Galaxy. [Collection requirements](collections/requirements.yml)

```sh
ansible-galaxy collection install -r collections/requirements.yml
```

Alternatively, install the collection from the bundled archive on a control node that already has Ansible. The archive supplies only the collection. An offline install of the Python dependencies requires locally available packages. [Offline collection](offline-collections/requirements.yml)

```sh
(
  cd offline-collections &&
  sha256sum -c SHA256SUMS &&
  ansible-galaxy collection install --offline -r requirements.yml
)
```

## Development and dependency updates

For local development, install both Python requirements files in the activated virtual environment. The development dependencies include `ansible-lint`, `yamllint`, and `pytest`.

```sh
python -m pip install --require-hashes -r requirements.txt -r requirements-dev.txt
```

After installing the Ansible collection, run the same validation commands used by [CI](.github/workflows/ci.yml).

```sh
yamllint .
ansible-lint .
ansible-playbook site.yml --syntax-check
python -m pytest -v
```

Maintain direct Python dependencies in [requirements.in](requirements.in) and [requirements-dev.in](requirements-dev.in). Generate the pinned requirements files with `pip-tools` using Python 3.12. Constrain the development dependencies to the runtime versions so both files can be installed together.

```sh
python -m pip install pip-tools
pip-compile --generate-hashes requirements.in
pip-compile --generate-hashes --constraint requirements.txt requirements-dev.in
```

To upgrade existing pins, add `--upgrade` to both compile commands and rerun validation in a fresh virtual environment. Commit the input files and generated requirements files together. When upgrading `ansible.windows`, update the online collection requirements, offline archive, offline requirements, and checksum together.

## Configure and deploy

1. Set the VM addresses in [inventory/hosts.yml](inventory/hosts.yml). The Linux hosts need Python 3, SSH access, and a user with sudo privileges. The defaults are `sysadmin` and `~/.ssh/id_ed25519`. [Linux connection settings](inventory/group_vars/all.yml)
2. Enable WinRM on Windows Server. The inventory connects as `Administrator` using NTLM over HTTP on port 5985 with WinRM message encryption required. Supply the Windows password as `ansible_password` in the encrypted Vault file. Use `--ask-vault-pass` to unlock it or substitute `--vault-password-file` with your local password file. [Windows connection settings](inventory/group_vars/windows/vars.yml) · [Vault file](inventory/group_vars/windows/vault.yml)
3. Verify APT access on the offline Ubuntu hosts as described above. Make sure both the control node and `lb-01` can reach all three web backends on HTTP port 80 with the default configuration.

Check connectivity and deploy.

```sh
ansible 'linux_web:loadbalancers' -m ansible.builtin.ping
ansible windows -m ansible.windows.win_ping --ask-vault-pass
ansible-playbook site.yml --ask-vault-pass
```

Add `-K` to the deployment command if your Linux user needs a sudo password.

`site.yml` applies the Linux baseline, deploys the Nginx sites, configures HAProxy, and installs IIS and checks its HTTP response. HAProxy builds its server list from the parent `web` group, uses each host's `http_port` (80 by default), and checks backends with `GET /`. Nginx listens on `nginx_port` and serves content from `/var/www/static-site` by default. If you change the Nginx port, set the matching `http_port` for those Linux hosts. [Site playbook](site.yml) · [HAProxy template](roles/haproxy/templates/haproxy.cfg.j2) · [Web settings](inventory/group_vars/web.yml)

## Verify the deployment

Use the load balancer address from your inventory. With all backends healthy, the responses should include `Welcome to web-01`, `Welcome to web-02`, and `Welcome to win-01`.

```sh
LB_IP=192.168.122.186
for request in 1 2 3 4 5 6; do
  curl -fsS "http://${LB_IP}/" | grep 'Welcome to'
done
```

Run the direct backend check from the control node with `ansible-playbook playbooks/health-check.yml`. This standalone playbook checks all backends on port 80. The Python script accepts a list of URLs and exits with an error if any request fails or returns a non-2xx response. [HTTP check playbook](playbooks/health-check.yml) · [Python health check](scripts/python/health-check.py)

## Standalone playbooks

Run these separately from `site.yml`.

| Playbook | Purpose |
|---|---|
| [Windows health check](playbooks/windows-health-check.yml) | Reports OS name, free disk space, WinRM status, and the five processes using the most memory. Run with `--ask-vault-pass`. |
| [Salt minion setup](playbooks/salt-minion-setup.yml) | Installs and enables Salt minions on the Linux web hosts. Set `salt_master_ip` for your Salt master. The current playbook downloads its signing key and source configuration from the internet on each target. Offline use requires adapting it to use locally available files and packages. [Example Nginx Salt state](playbooks/nginx.sls) |

## Roadmap

- [ ] Publish the internal APT repository on `repo-01` and configure the offline Ubuntu hosts to use it
- [ ] Verify idempotency across the full deployment
- [ ] Deploy PostgreSQL
- [ ] Harden SSH and manage the firewall
- [ ] Add configuration drift detection and infrastructure monitoring
- [ ] Automate backups
- [ ] Add CI/CD integration
