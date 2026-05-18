# Aide-Memoire Demo Jury

## Ce qu'on a fait
Reseau emule avec 8 switches OVS, 4 VLANs, pare-feu, LAG 4 liens. Monitoring Prometheus + Grafana avec alertes visuelles et sonores.

## Fichiers importants
| Fichier | Role |
|---------|------|
| topo.py | Creer tout le reseau (switches, hosts, IP, routes, iptables, LAG, sFlow) |
| run_automation.sh | Orchestrer le demarrage en 8 phases |
| monitoring/gen_metrics.sh | Generer les metriques toutes les minutes (cron) |
| monitoring/test_alert.sh | Injecter une alerte temporaire |
| monitoring/alerts.yml | Regles Prometheus (SwitchDown, IDS, etc.) |
| monitoring/dashboard.json | Dashboard Grafana principal |
| /usr/local/bin/set_alert_on.sh | Activer l'alerte continue |
| /usr/local/bin/set_alert_off.sh | Desactiver l'alerte |

## Commandes demo

### Lancer le projet
```bash
cd ~/iset_new && sudo python3 topo.py
```

### Activer l'alerte (pour le jury)
```bash
sudo /usr/local/bin/set_alert_on.sh
```

### Desactiver l'alerte
```bash
sudo /usr/local/bin/set_alert_off.sh
```

### URLs a ouvrir
| Page | URL |
|------|-----|
| Grafana dashboard | http://192.168.59.3:3000/d/1afebb53 |
| Page alertes (recommandee) | http://192.168.59.3:9098 |
| Chatbot AI | http://192.168.59.3:9099/chat |

## Deroule Demo (3 min)
1. Ouvrir **http://192.168.59.3:9098/** — page verte "Operationnel"
2. **Cliquer sur la page** pour activer le son (bip de test + "Alarme sonore activee")
3. **SSH** → `sudo /usr/local/bin/set_alert_on.sh`
4. Montrer le **trafic VLAN** et les **commutateurs** qui changent
5. Apres ~50s: **popup rouge + alarme sonore** — "SwitchDown" + "IDSAttackDetected"
6. Expliquer: "L'alerte reste jusqu'a ce que l'admin intervienne"
7. **SSH** → `sudo /usr/local/bin/set_alert_off.sh` — tout redevient vert
