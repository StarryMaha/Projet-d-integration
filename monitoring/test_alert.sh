#!/bin/bash
# Test alert: creates a clean metrics file with alert-triggering values
OUT=/var/lib/prometheus/node-exporter
cat > $OUT/iset_metrics.prom << 'EOF'
# HELP iset_switch_status Simulated switch status (1=up, 0=down)
# TYPE iset_switch_status gauge
iset_switch_status{switch="s0_ISP",ip="10.0.0.0"} 1
iset_switch_status{switch="s1_FW",ip="10.0.1.1"} 1
iset_switch_status{switch="s2_FED",ip="10.0.1.2"} 1
iset_switch_status{switch="s3_Admin",ip="10.0.10.1"} 1
iset_switch_status{switch="s4_Etud",ip="10.0.20.1"} 1
iset_switch_status{switch="s5_Ensg",ip="10.0.30.1"} 1
iset_switch_status{switch="s6_Guest",ip="10.0.40.1"} 0
iset_switch_status{switch="s7_Serveurs",ip="10.0.99.1"} 1
# HELP iset_ids_alerts_total IDS alerts
# TYPE iset_ids_alerts_total counter
iset_ids_alerts_total{severity="critical"} 5
iset_ids_alerts_total{severity="warning"} 3
iset_ids_alerts_total{severity="info"} 2
# HELP iset_vlan_traffic Traffic
# TYPE iset_vlan_traffic gauge
iset_vlan_traffic{vlan="Admin",subnet="10.0.10.0/24"} 1000000
iset_vlan_traffic{vlan="Etud",subnet="10.0.20.0/24"} 2000000
iset_vlan_traffic{vlan="Ensg",subnet="10.0.30.0/24"} 500000
iset_vlan_traffic{vlan="Guest",subnet="10.0.40.0/24"} 100000
iset_vlan_traffic{vlan="Serveurs",subnet="10.0.99.0/24"} 2000000
iset_auth_requests_total{status="success"} 50
iset_auth_requests_total{status="rejected"} 5
EOF
chown prometheus:prometheus $OUT/iset_metrics.prom 2>/dev/null || true
echo "ALERT TEST: s6_Guest=DOWN + critical IDS=5"
echo "Awaiting Prometheus scrape (up to 15s)..."
echo "After test: sudo /usr/local/bin/gen_metrics.sh"
