# Fiche Technique - Supervision Reseau ISET Zaghouan

## 1. Infrastructure Reseau

**Plateforme**: Mininet VM (Ubuntu) - 192.168.59.3
**Hyperviseur**: Oracle VirtualBox
**Ressources VM**: 7.8 GB RAM, 2 CPUs, 2.2 GB libre

### Commutateurs Open vSwitch (8)
| Switch | Role | Sous-reseau |
|--------|------|-------------|
| s0 | ISP (AC_ISET_ZG) | 10.0.0.0/31 |
| s1 | FW (Pare-feu) | 10.0.1.1/24 |
| s2 | FED (Distribution) | 10.0.1.2/24 |
| s3 | Admin/Bibliotheque | 10.0.10.0/24 |
| s4 | Etud/Lab12 | 10.0.20.0/24 |
| s5 | Ensg/Techniciens | 10.0.30.0/24 |
| s6 | Guest/Lab14 | 10.0.40.0/24 |
| s7 | Serveurs | 10.0.99.0/24 |

Mode: failMode=standalone sur tous les switches

### Liaison Aggregee (LAG)
- 4 liens entre FW (bond0, mode=802.3ad) et FED (balance-tcp, LACP)
- Augmente la bande passante et la redondance

## 2. Securite (iptables)

**FW namespace (s1)**:
- Regles RBAC: Guest bloque vers Serveurs (DROP)
- NAT MASQUERADE pour acces internet
- Forward par defaut: DROP, ACCEPT pour les flux autorises

**Commandes cles**:
```bash
iptables -A FORWARD -s 10.0.40.0/24 -d 10.0.99.0/24 -j DROP
iptables -t nat -A POSTROUTING -o <iface> -j MASQUERADE
```

## 3. Services

| Service | Port | URL |
|---------|------|-----|
| Serveur Web | 80 | http://192.168.59.3:80 |
| Prometheus | 9090 | http://192.168.59.3:9090 |
| Grafana | 3000 | http://192.168.59.3:3000 |
| AI Agent | 9099 | http://192.168.59.3:9099/chat |
| Alert Viewer | 9098 | http://192.168.59.3:9098 |

## 4. Monitoring

### Collecte de Metriques
- **Frequence**: Toutes les 10s (Prometheus scrape)
- **Exportateur**: node_exporter (port 9100)
- **Metriques personnalisees**: Textfile collector dans /var/lib/prometheus/node-exporter/

### Metriques Generees (gen_metrics.sh)
| Metrique | Description |
|----------|-------------|
| iset_switch_status | Etat des commutateurs (1=up, 0=down) |
| iset_vlan_traffic | Trafic VLAN en bps |
| iset_switch_cpu | CPU des switches (%) |
| iset_switch_memory | Memoire des switches (%) |
| iset_lag_traffic | Trafic LAG en bps |
| iset_auth_requests_total | Requetes auth (success/rejected) |
| iset_ids_alerts_total | Alertes IDS (critical/warning/info) |

Execution: cron root chaque minute, fichier chown a prometheus

### Regles d'Alerte Prometheus (alerts.yml)
| Regle | Condition | Severite | Delai |
|-------|-----------|----------|-------|
| SwitchDown | iset_switch_status == 0 | critical | 10s |
| IDSAttackDetected | ids_alerts_total{critical} > 0 | critical | 10s |
| HighBandwidthUsage | vlan_traffic > 8e6 | warning | 60s |
| HighSwitchCPU | switch_cpu > 80 | warning | 120s |

## 5. Visualisation (Grafana)

### Dashboard Principal
- UID: 1afebb53 ("ISET Zaghouan - Supervision Reseau")
- Panneaux: topologie, trafic VLAN, CPU/Mem, LAG, trafic serveurs, alertes IDS, auth
- Barre d'alerte avec popup visuel
- Alarme sonore (beep continu)

### Dashboard WiFi (uid: e0c8daf6)
- Points d'acces simules
- Clients, signal, bande passante

### Dashboard Securite (uid: c0359dfa)
- Regles RBAC, timeline IDS, statistiques auth

## 6. Scripts Disponibles

| Script | Fonction |
|--------|----------|
| /usr/local/bin/gen_metrics.sh | Genere les metriques toutes les minutes (cron) |
| /usr/local/bin/test_alert.sh | Injecte une alerte test (s6_Guest=DOWN) |
| /usr/local/bin/set_alert_on.sh | Active l'alerte en continu |
| /usr/local/bin/set_alert_off.sh | Desactive l'alerte et restaure |
| /usr/local/bin/alert_server.py | Serveur HTTP pour la page d'alertes (port 9098) |
| /usr/local/bin/ai_agent.py | Agent AI conversationnel (port 9099) |

## 7. Fichiers du Projet

**Emplacement**: ~/iset_new/
```
topo.py                    # Topologie Mininet
run_automation.sh          # Script d'orchestration
monitoring/prometheus.yml  # Configuration Prometheus
monitoring/alerts.yml      # Regles d'alertes
monitoring/dashboard.json  # Dashboard Grafana principal
monitoring/gen_metrics.sh  # Generateur de metriques
monitoring/test_alert.sh   # Test d'alerte
monitoring/ai_agent.py     # Agent conversationnel
```
