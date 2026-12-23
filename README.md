# Ansible Infrastructure Lab

A hands-on Ansible lab on QEMU/KVM with libvirt. Two Ubuntu Nginx servers and a Windows Server IIS host serve static pages behind an Ubuntu HAProxy load balancer. Each page shows the backend's inventory name so you can see which server handled a request.

## Infrastructure

| Node | Inventory group | Purpose |
|---|---|---|
| Control node | | Runs Ansible and checks backend HTTP responses |
| `repo-01` | `repository_servers` | Has internet access and serves internal APT packages and Windows installers over HTTP |
| `web-01`, `web-02` | `linux_web` under `web` | Serve the static site with Nginx |
| `win-01` | `windows` under `web` | Serves the static site with IIS |
| `lb-01` | `loadbalancers` | Listens on port 80 and sends requests round-robin to healthy backends |
| `db-01` | `db` | Reserved for the planned PostgreSQL deployment |

## Network and package access

The managed workload VMs are offline but reachable on the lab network. `repo-01` has internet access and hosts both repositories using Nginx on port 80. The Ubuntu hosts use an internal APT repository, and `win-01` downloads its 7-Zip installer from the same server. The control node's Python and Ansible dependencies have separate setup steps.

| Repository | Directory on `repo-01` | URL |
|---|---|---|
| Ubuntu packages | `/srv/repository/apt` | `http://192.168.122.200/apt/` |
| Windows installers | `/srv/repository/windows/installers` | `http://192.168.122.200/windows/installers/` |

### APT repository

The [repo_server](roles/repo_server/tasks/main.yml) role installs Nginx and the repository tools, creates the directories, and enables the static repository site. The [apt_repo_publish](roles/apt_repo_publish/tasks/main.yml) role downloads packages and triggers a chain of [handlers](roles/apt_repo_publish/handlers/main.yml) when APT reports new downloads. The handlers generate `Packages.gz`, generate `Release`, and sign it with GPG to produce `InRelease`. The role flushes these handlers before Windows installer publishing begins.

The [apt_repo_client](roles/apt_repo_client/tasks/main.yml) role deploys the repository public key, disables the Ubuntu and Salt source files if present, configures the internal flat APT repository, and refreshes the package index on the `offline_linux` group. The repository URL is configured in [apt_repo_client defaults](roles/apt_repo_client/defaults/main.yml).

Before deploying, prepare a GPG signing key in the SSH user's keyring on `repo-01`. Set its fingerprint in [apt_repo_publish defaults](roles/apt_repo_publish/defaults/main.yml), export the corresponding public key into `roles/apt_repo_client/files/repo-key.gpg`, and store the key passphrase as the Vault-encrypted `apt_repo_publish_signing_passphrase` variable in `roles/apt_repo_publish/vars/main.yml`.

The current publishing implementation still needs the following work for reliable unattended deployment.

- Ensure the signing user can write `InRelease`. The signing handler runs without sudo, while the repository directory is created as `root:root` with mode `0755`.
- Configure GPG loopback pinentry and passphrase input for the non-interactive signing handler, and suppress sensitive task output.
- Include all required packages and dependencies, including `htop` and `tree` for the Linux baseline. APT's download-only install resolves dependencies against the repository server's installed packages, so verify coverage for the offline hosts' Ubuntu release and architecture.
- Regenerate missing or stale metadata when an earlier publishing run failed or when no new package downloads occur.

### Windows installer repository

The [windows_repo_publish](roles/windows_repo_publish/tasks/main.yml) role downloads a pinned 64-bit 7-Zip MSI from the upstream release using `get_url` and checks its SHA256 checksum. The [windows_common](roles/windows_common/tasks/main.yml) role installs it from the internal URL using `win_package` with checksum and digital signature verification enabled.

The installer version and checksum are shared in [inventory/group_vars/all.yml](inventory/group_vars/all.yml), the upstream MSI URL is in [windows_repo_publish defaults](roles/windows_repo_publish/defaults/main.yml), and the internal Windows installer URL is in [Windows inventory settings](inventory/group_vars/windows/vars.yml). Update the version, URL, and checksum together when upgrading the installer.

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

1. Set the VM addresses in [inventory/hosts.yml](inventory/hosts.yml). The Linux hosts need Python 3, SSH access, and a user with sudo privileges. The defaults are `sysadmin`, `~/.ssh/id_ed25519`, and `/usr/bin/python3.14` for the managed-host Python interpreter. [Linux connection settings](inventory/group_vars/all.yml)
2. Enable WinRM on Windows Server. The inventory connects as `Administrator` using NTLM over HTTP on port 5985 with WinRM message encryption required. Supply the Windows password as `ansible_password` in the encrypted Vault file. Use `--ask-vault-pass` to unlock it or substitute `--vault-password-file` with your local password file. [Windows connection settings](inventory/group_vars/windows/vars.yml) · [Vault file](inventory/group_vars/windows/vault.yml)
3. Prepare the repository signing key and Vault variable as described above, and ensure `repo-01` can access upstream packages and installers. The offline hosts must be able to reach `repo-01` on HTTP port 80. Make sure both the control node and `lb-01` can reach all three web backends on the same port.

Check connectivity and deploy.

```sh
ansible linux -m ansible.builtin.ping
ansible windows -m ansible.windows.win_ping --ask-vault-pass
ansible-playbook site.yml --ask-vault-pass
```

Add `-K` to the deployment command if your Linux user needs a sudo password.

`site.yml` first configures the repository server and publishes APT packages and Windows installers. It then configures the offline Ubuntu clients' APT sources, applies the Linux baseline, deploys the Nginx sites, configures HAProxy, installs 7-Zip and IIS on Windows, and checks the IIS HTTP response. HAProxy builds its server list from the parent `web` group, uses each host's `http_port` (80 by default), and checks backends with `GET /`. Nginx listens on `nginx_port` and serves content from `/var/www/static-site` by default. If you change the Nginx port, set the matching `http_port` for those Linux hosts. [Site playbook](site.yml) · [HAProxy template](roles/haproxy/templates/haproxy.cfg.j2) · [Web settings](inventory/group_vars/web.yml)

## Verify the deployment

Check the published repository metadata and Windows installer from the control node. Verify that the offline Ubuntu hosts can refresh their APT indexes using the internal source.

```sh
curl -fsS http://192.168.122.200/apt/InRelease -o /dev/null
curl -fsSI http://192.168.122.200/windows/installers/7z2606-x64.msi
ansible offline_linux -b -m ansible.builtin.apt -a 'update_cache=true'
```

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

- [x] Implement internal APT repository publishing and offline Ubuntu client configuration
- [x] Implement Windows installer publishing and installation from the internal repository
- [ ] Complete unattended APT signing and verify offline package coverage and metadata recovery
- [ ] Verify idempotency across the full deployment
- [ ] Deploy PostgreSQL
- [ ] Harden SSH and manage the firewall
- [ ] Add configuration drift detection and infrastructure monitoring
- [ ] Automate backups
- [ ] Add CI/CD integration
