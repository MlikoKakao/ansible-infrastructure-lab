# Ansible Infrastructure Lab

A hands-on Ansible lab running Ubuntu Server VMs on QEMU/KVM with libvirt. Ansible deploys a static site to two Nginx servers and configures HAProxy to load-balance HTTP traffic between them.

## Infrastructure

| Node | Inventory group | Purpose |
|---|---|---|
| Control node | | Runs Ansible over SSH |
| `web-01`, `web-02` | `web` | Serve the static site on port 80 |
| `lb-01` | `loadbalancers` | Accepts HTTP on port 80 and distributes requests round-robin across healthy web servers |
| `db-01` | `db` | Reserved for the planned PostgreSQL deployment |

## Deploy the lab

Install Ansible on the control node and have the web and load-balancer VMs running with Python 3, SSH access, and a user who can run `sudo`. The load balancer needs to reach both web VMs on port 80.

Set your VM addresses, SSH user, and private key path. The SSH defaults are `sysadmin` and `~/.ssh/id_ed25519`. [Inventory](inventory/hosts.yml) · [SSH settings](inventory/group_vars/all.yml)

Run these commands from the repository root so Ansible uses the configured inventory. [ansible.cfg](ansible.cfg)

```sh
ansible 'web:loadbalancers' -m ansible.builtin.ping
ansible-playbook playbooks/nginx-setup.yaml
ansible-playbook playbooks/haproxy-setup.yaml
```

Add `-K` to the playbook commands if your SSH user needs to enter a sudo password.

- The Nginx playbook configures the static site using web group variables and renders a page showing each backend's inventory name, system hostname, and IP address. The default document root is `/var/www/static-site`. The playbook runs `nginx -t` before reloading Nginx when the site configuration changes. [Nginx playbook](playbooks/nginx-setup.yaml) · [Web group variables](inventory/group_vars/web.yml)
- The HAProxy playbook builds its backend list from the `web` inventory group and validates the generated configuration before installing it. HAProxy checks each server with `GET /`. Backend connections use port 80, so update the HAProxy template as well if you change `nginx_port`. [HAProxy playbook](playbooks/haproxy-setup.yaml) · [HAProxy template](playbooks/templates/haproxy.cfg.j2)

## Verify load balancing

From a machine that can reach `lb-01`, run the following with the load balancer's address from your inventory. With both backends healthy, repeated requests should show both `Welcome to web-01` and `Welcome to web-02`.

```sh
LB_IP=192.168.122.186
for request in 1 2 3 4; do
  curl -fsS "http://${LB_IP}/" | grep 'Welcome to'
done
```

## Roadmap

- [ ] Verify playbook idempotency
- [ ] PostgreSQL deployment
- [ ] SSH hardening and firewall management
- [ ] Reusable Ansible roles
- [ ] Configuration drift detection
- [ ] Infrastructure monitoring
- [ ] Automated backups
- [ ] CI/CD integration

## Project Objectives

- Develop practical infrastructure automation skills.
- Design reproducible and idempotent configurations.
- Practise Linux administration and network troubleshooting.
- Explore infrastructure reliability and security principles.
