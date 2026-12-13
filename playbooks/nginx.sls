nginx:
    pkg.installed: []

    service.running:
     - enable: true
     - require:
        - pkg: nginx
