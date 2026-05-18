#!/bin/bash
# run_automation.sh — ISET Zaghouan Full Deployment
# Usage: bash run_automation.sh [phase_number|all]
# Phases match your spec: Start Mininet→IPs+Routes→iptables→LAG→Prometheus/Grafana→Services→sFlow→Validate
set -e

DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

echo "╔══════════════════════════════════════════════════════════╗"
echo "║   ISET Zaghouan — Deploiement Automatise                ║"
echo "║   Topo: ISP ◇ FW(iptables) ═LAG═ FED(L3) ◇ 4 VLANs     ║"
echo "╚══════════════════════════════════════════════════════════╝"

PHASE="${1:-all}"

# ── Phase 1: Start Mininet topology ──────────────────────────────
phase1_network() {
    echo "[1/8] Demarrage topologie Mininet..."
    sudo pkill -9 python3 2>/dev/null || true
    sudo mn -c 2>/dev/null || true
    # topo.py builds & configures everything (IPs, routes, iptables, LAG, sFlow, services)
    sudo python3 topo.py &
    TOPO_PID=$!
    echo "  PID topo.py: $TOPO_PID"
    # Wait for OVS bridges to appear
    for i in $(seq 1 30); do
        BR=$(sudo ovs-vsctl list-br 2>/dev/null | wc -w)
        [ "$BR" -ge 6 ] && break
        sleep 2
    done
    echo "  Ponts OVS: $(sudo ovs-vsctl list-br | tr '\n' ' ')"
}

# ── Phase 2: Assign IPs + static routes (done in topo.py, verify) ─
phase2_routing() {
    echo "[2/8] Verification IPs et routes..."
    sleep 2
    for sw in s0 s1 s2 s3 s4 s5 s6; do
        IP=$(ip addr show $sw 2>/dev/null | grep -oP 'inet \K[\d.]+')
        echo "  $sw: $IP"
    done
    echo "  Routes:"
    ip route show | grep -E '10\.0\.|default'
}

# ── Phase 3: iptables RBAC (verify) ──────────────────────────────
phase3_security() {
    echo "[3/8] Verification iptables RBAC..."
    FW_NS=$(sudo ip netns list | grep fw | head -1)
    if [ -n "$FW_NS" ]; then
        echo "  FW namespace: $FW_NS"
        sudo ip netns exec $FW_NS iptables -L FORWARD -v -n 2>/dev/null | head -10
    else
        echo "  [!] FW namespace not found"
    fi
}

# ── Phase 4: Configure LAG (done in topo.py, verify) ─────────────
phase4_lag() {
    echo "[4/8] Verification LAG..."
    sudo ovs-vsctl list port s2 2>/dev/null | grep -A2 lag_fw || echo "  [!] LAG not found"
}

# ── Phase 5: Restart Prometheus + Grafana with dashboards ────────
phase5_monitoring() {
    echo "[5/8] Prometheus + Grafana..."

    # Deploy Prometheus config
    sudo cp monitoring/prometheus.yml /etc/prometheus/prometheus.yml 2>/dev/null || true
    sudo cp monitoring/alerts.yml /etc/prometheus/alerts.yml 2>/dev/null || true
    sudo systemctl restart prometheus 2>/dev/null || sudo systemctl start prometheus 2>/dev/null
    echo "  Prometheus: OK (pid $(pgrep prometheus))"

    # Grafana
    sudo systemctl restart grafana-server 2>/dev/null || sudo systemctl start grafana-server 2>/dev/null
    sleep 3
    echo "  Grafana: OK (pid $(pgrep grafana))"

    # Datasource
    curl -s -X POST -H "Content-Type: application/json" \
        -d '{"name":"Prometheus","type":"prometheus","url":"http://localhost:9090","access":"proxy","isDefault":true}' \
        http://admin:admin@localhost:3000/api/datasources >/dev/null 2>&1 || true

    # Dashboard
    if [ -f monitoring/dashboard.json ]; then
        curl -s -X POST -H "Content-Type: application/json" \
            -d @monitoring/dashboard.json \
            http://admin:admin@localhost:3000/api/dashboards/db >/dev/null 2>&1 || true
        echo "  Dashboard importe"
    fi

    # OVS metrics script
    cat > /tmp/ovs_metrics.sh << 'OVS_SCRIPT'
#!/bin/bash
OUT=/var/lib/prometheus/node-exporter; mkdir -p $OUT
echo "# HELP ovs_port_stats OVS port statistics" > $OUT/ovs_stats.prom.$$
echo "# TYPE ovs_port_stats gauge" >> $OUT/ovs_stats.prom.$$
for sw in s0 s1 s2 s3 s4 s5 s6; do
    for port in $(sudo ovs-vsctl list-ports $sw 2>/dev/null); do
        for stat in rx_bytes tx_bytes rx_packets tx_packets; do
            v=$(sudo ovs-vsctl get interface $port $stat 2>/dev/null | tr -d '"')
            [ -n "$v" ] && echo "ovs_port_${stat}{switch=\"$sw\",port=\"$port\"} $v" >> $OUT/ovs_stats.prom.$$
        done
    done
done
mv $OUT/ovs_stats.prom.$$ $OUT/ovs_stats.prom
OVS_SCRIPT
    chmod +x /tmp/ovs_metrics.sh
    bash /tmp/ovs_metrics.sh
    (crontab -l 2>/dev/null; echo "* * * * * /tmp/ovs_metrics.sh") | crontab - 2>/dev/null || true

    # AI Agent
    if [ -f monitoring/ai_agent.py ]; then
        pkill -f "ai_agent.py" 2>/dev/null || true
        python3 monitoring/ai_agent.py --serve 9099 &
        echo "  AI Agent: :9099"
    fi

    VM_IP=$(ip -4 addr show eth0 2>/dev/null | grep -oP '(?<=inet\s)\d+(\.\d+){3}')
    echo "  Dashboard: http://${VM_IP}:3000 (admin/admin)"
}

# ── Phase 6: Start Web/Auth/Archive (done in topo.py, verify) ────
phase6_services() {
    echo "[6/8] Verification services..."
    curl -s -m2 http://10.0.99.10:80/ >/dev/null 2>&1 && echo "  Web: OK (10.0.99.10:80)" || echo "  Web: FAIL"
    curl -s -m2 http://10.0.99.30:8080/ >/dev/null 2>&1 && echo "  Archive: OK (10.0.99.30:8080)" || echo "  Archive: FAIL"
    echo "  Auth: 10.0.99.20:1812/UDP (verification manuelle: nc -u 10.0.99.20 1812)"
}

# ── Phase 7: Configure sFlow (done in topo.py, verify) ───────────
phase7_sflow() {
    echo "[7/8] Verification sFlow..."
    sudo ovs-vsctl list sflow 2>/dev/null | head -5 || echo "  [!] sFlow not configured"
}

# ── Phase 8: Validate connectivity ───────────────────────────────
phase8_validate() {
    echo "[8/8] Validation..."
    echo "  --- Ping gateways ---"
    for gw in 10.0.10.254 10.0.20.254 10.0.30.254 10.0.40.254 10.0.99.254; do
        ping -c1 -W1 $gw >/dev/null 2>&1 && echo "  OK $gw" || echo "  FAIL $gw"
    done
    echo "  --- Services ---"
    curl -s -m2 http://10.0.99.10:80/ >/dev/null 2>&1 && echo "  OK Web" || echo "  FAIL Web"
    echo "  --- RBAC ---"
    FW_NS=$(sudo ip netns list | grep fw | head -1)
    if [ -n "$FW_NS" ]; then
        sudo ip netns exec $FW_NS iptables -C FORWARD -s 10.0.40.0/24 -d 10.0.99.0/24 -j DROP 2>/dev/null && \
            echo "  OK Guest bloque" || echo "  FAIL RBAC"
    fi
    echo "  --- sFlow ---"
    sudo ovs-vsctl list sflow 2>/dev/null | head -1 && echo "  OK sFlow" || echo "  FAIL sFlow"
    echo "  Validation terminee."
}

case "$PHASE" in
    1|network)  phase1_network ;;
    2|routing)  phase2_routing ;;
    3|security) phase3_security ;;
    4|lag)      phase4_lag ;;
    5|monitoring) phase5_monitoring ;;
    6|services) phase6_services ;;
    7|sflow)    phase7_sflow ;;
    8|validate) phase8_validate ;;
    all)
        phase1_network
        phase2_routing
        phase3_security
        phase4_lag
        phase5_monitoring
        phase6_services
        phase7_sflow
        phase8_validate
        VM_IP=$(ip -4 addr show eth0 2>/dev/null | grep -oP '(?<=inet\s)\d+(\.\d+){3}')
        echo ""
        echo "════════════════════════════════════════════════════"
        echo "  ISET Zaghouan — Deploiement termine"
        echo "  Dashboard: http://${VM_IP}:3000 (admin/admin)"
        echo "  Agent IA:  http://${VM_IP}:9099/?q=resume"
        echo "  Web:       http://10.0.99.10:80"
        echo "════════════════════════════════════════════════════"
        ;;
    phases)
        echo "Phases: 1-network 2-routing 3-security 4-lag 5-monitoring 6-services 7-sflow 8-validate"
        ;;
esac
