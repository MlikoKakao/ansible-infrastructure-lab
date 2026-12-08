# Ansible Infrastructure Lab

A hands-on infrastructure automation project focused on Linux system administration, configuration management and reproducible infrastructure deployments.

## Technology Stack

- Ansible
- QEMU/KVM
- libvirt
- Ubuntu Server
- Nginx
- Git

## Infrastructure

| Node | Purpose |
|---|---|
| Control node | Ansible orchestration |
| web-01 | Nginx web server |
| web-02 | Nginx web server |
| db-01 | Database server (planned) |
| lb-01 | HAProxy load balancer (planned) |

## Implemented Features

- Multi-node virtualised infrastructure
- SSH key-based authentication
- Inventory-based host management
- Automated Nginx installation and configuration
- Static website deployment

## Roadmap

- [ ] Verify playbook idempotency
- [ ] HAProxy load balancing
- [ ] Dynamic configuration using Jinja2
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
