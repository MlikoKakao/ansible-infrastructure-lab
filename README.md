# Ansible Infrastructure Lab

A hands-on Ansible lab on QEMU/KVM with libvirt. Two Ubuntu Nginx servers and a Windows Server IIS host serve static pages behind an Ubuntu HAProxy load balancer. Each page shows the backend's inventory name so you can see which server handled a request.

## Infrastructure

| Node | Inventory group | Purpose |
|---|---|---|
| Control node | | Runs Ansible and checks backend HTTP responses |
| `web-01`, `web-02` | `linux_web` under `web` | Serve the static site with Nginx |
| `win-01` | `windows` under `web` | Serves the static site with IIS |
| `lb-01` | `loadbalancers` | Listens on port 80 and sends requests round-robin to healthy backends |
| `db-01` | `db` | Reserved for the planned PostgreSQL deployment |

## Set up the control node

Run commands from the repository root so Ansible picks up the default inventory in [ansible.cfg](ansible.cfg). Install the pinned Ansible and Python dependencies, including `pywinrm` and `requests`. [requirements.txt](requirements.txt)

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

The pinned Ansible distribution includes `ansible.windows`. To install the collection from the bundled archive on a control node that already has Ansible, run the following from the repository root. The archive supplies only the collection. An offline install of the Python dependencies requires locally available packages. [Offline collection](offline-collections/requirements.yml)

```sh
(
  cd offline-collections &&
  sha256sum -c SHA256SUMS &&
  ansible-galaxy collection install --offline -r requirements.yml
)
```

## Configure and deploy

1. Set the VM addresses in [inventory/hosts.yml](inventory/hosts.yml). The Linux hosts need Python 3, SSH access, and a user with sudo privileges. The defaults are `sysadmin` and `~/.ssh/id_ed25519`. [Linux connection settings](inventory/group_vars/all.yml)
2. Enable WinRM on Windows Server. The inventory connects as `Administrator` using NTLM over HTTP on port 5985 with WinRM message encryption required. Supply the Windows password as `ansible_password` in the encrypted Vault file. Use `--ask-vault-pass` to unlock it or substitute `--vault-password-file` with your local password file. [Windows connection settings](inventory/group_vars/windows/vars.yml) · [Vault file](inventory/group_vars/windows/vault.yml)
3. Make sure both the control node and `lb-01` can reach all three web backends on HTTP port 80 with the default configuration.

Check connectivity and deploy.

```sh
ansible 'linux_web:loadbalancers' -m ansible.builtin.ping
ansible windows -m ansible.windows.win_ping --ask-vault-pass
ansible-playbook site.yml --ask-vault-pass
```

Add `-K` to the deployment command if your Linux user needs a sudo password.

[site.yml](site.yml) deploys the Nginx sites, installs IIS and checks its HTTP response, configures HAProxy, then runs an HTTP check against each backend from the control node. HAProxy builds its server list from the parent `web` group, uses each host's `http_port` (80 by default), and checks backends with `GET /`. Nginx listens on `nginx_port` and serves content from `/var/www/static-site` by default. If you change the Nginx port, set the matching `http_port` for those Linux hosts. The playbook's HTTP check currently uses port 80 for all backends. [HAProxy template](playbooks/templates/haproxy.cfg.j2) · [Web settings](inventory/group_vars/web.yml) · [HTTP check playbook](playbooks/health-check.yml)

## Verify the deployment

Use the load balancer address from your inventory. With all backends healthy, the responses should include `Welcome to web-01`, `Welcome to web-02`, and `Welcome to win-01`.

```sh
LB_IP=192.168.122.186
for request in 1 2 3 4 5 6; do
  curl -fsS "http://${LB_IP}/" | grep 'Welcome to'
done
```

Rerun the direct backend check with `ansible-playbook playbooks/health-check.yml`. The Python script accepts a list of URLs and exits with an error if any request fails or returns a non-2xx response. [Python health check](scripts/python/health-check.py)

## Standalone playbooks

Run these separately from `site.yml`.

| Playbook | Purpose |
|---|---|
| [Windows health check](playbooks/windows-health-check.yml) | Reports OS name, free disk space, WinRM status, and the five processes using the most memory. Run with `--ask-vault-pass`. |
| [Linux baseline](playbooks/linux-baseline.yml) | Installs common tools and Nginx, enables and starts Nginx, and records the hostname in `/opt/automation/hostname` on the Linux web hosts. |
| [Salt minion setup](playbooks/salt-minion-setup.yml) | Installs and enables Salt minions on the Linux web hosts. Set `salt_master_ip` for your Salt master. [Example Nginx Salt state](playbooks/nginx.sls) |

## Roadmap

- [ ] Verify idempotency across the full deployment
- [ ] Deploy PostgreSQL
- [ ] Harden SSH and manage the firewall
- [ ] Extract reusable Ansible roles
- [ ] Add configuration drift detection and infrastructure monitoring
- [ ] Automate backups
- [ ] Add CI/CD integration
