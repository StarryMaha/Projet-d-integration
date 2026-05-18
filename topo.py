#!/usr/bin/env python3
"""
ISET Zaghouan — Network Topology (Mininet + OVS L3)
Architecture:
   ISP (AC_ISET_ZG) 10.0.0.0/31
     |
   FW_ISET_ZG (iptables) 10.0.0.1/31 ── 10.0.1.1/24
     ║║║║ (4-link LAG 10.255.0.0/29)
   SW_FED_ISET_Zaghouan 10.0.1.2/24
     ├── S1 Admin/Biblio  10.0.10.0/24  (4 pts)
     ├── S2 Etud/Lab12    10.0.20.0/24  (4 pts)
     ├── S3 Ensg/Techniciens 10.0.30.0/24 (4 pts)
     ├── S4 Guest/Lab14   10.0.40.0/24  (7 pts)
     └── Serveurs         10.0.99.0/24  (Web, Auth, Archive)
"""

from mininet.net import Mininet
from mininet.cli import CLI
from mininet.log import setLogLevel, info
from mininet.link import TCLink
from mininet.node import OVSSwitch
from time import sleep
import os

BW = 100  # Mbps per link

# ── Subnets ──────────────────────────────────────────────────────────
NET = {
    'isp':  '10.0.0.0/31',     # ISP link
    'lag':  '10.255.0.0/29',   # FW↔FED LAG
    's1':   '10.0.10.0/24',    # Admin/Biblio
    's2':   '10.0.20.0/24',    # Etud/Lab12
    's3':   '10.0.30.0/24',    # Ensg/Techniciens
    's4':   '10.0.40.0/24',    # Guest/Lab14
    'srv':  '10.0.99.0/24',    # Serveurs
    'mgmt': '10.255.0.0/24',   # Management
}

# Gateway per subnet (FED switch IPs)
GW = {
    's1':  '10.0.10.254',
    's2':  '10.0.20.254',
    's3':  '10.0.30.254',
    's4':  '10.0.40.254',
    'srv': '10.0.99.254',
}

# Host definitions
HOSTS = {
    'admin': {f'admin{i}': f'10.0.10.{10+i}/24' for i in range(1,5)},
    'etud':  {f'etud{i}':  f'10.0.20.{10+i}/24' for i in range(1,5)},
    'ensg':  {f'ensg{i}':  f'10.0.30.{10+i}/24' for i in range(1,5)},
    'guest': {f'guest{i}': f'10.0.40.{10+i}/24' for i in range(1,8)},
}

SERVERS = {
    'web':     '10.0.99.10/24',
    'auth':    '10.0.99.20/24',
    'archive': '10.0.99.30/24',
}

MONITOR = '10.0.99.100/24'


def config_network(net):
    info('*** Configuring network\n')

    # ── Root namespace: IP forwarding ──
    os.system('sysctl -w net.ipv4.ip_forward=1 >/dev/null 2>&1')

    # ── ISP switch s0 ──
    os.system('ifconfig s0 10.0.0.0/31 up')

    # ── Firewall namespace ──
    fw = net.get('fw')
    fw.cmd('sysctl -w net.ipv4.ip_forward=1 >/dev/null 2>&1')
    # ISP interface
    fw.cmd('ifconfig fw-eth0 10.0.0.1/31 up')
    # LAG bond (4 interfaces → bond0)
    fw.cmd('ip link add bond0 type bond mode 802.3ad 2>/dev/null || true')
    fw.cmd('ip link set bond0 type bond miimon 100')
    for i in range(1, 5):
        fw.cmd(f'ip link set fw-eth{i} down')
        fw.cmd(f'ip link set fw-eth{i} master bond0')
        fw.cmd(f'ip link set fw-eth{i} up')
    fw.cmd('ip link set bond0 up')
    fw.cmd('ip addr add 10.0.1.1/24 dev bond0')
    fw.cmd('ip addr add 10.255.0.1/24 dev bond0')
    # FW routes via FED
    for net_cidr in ['10.0.10.0/24','10.0.20.0/24','10.0.30.0/24',
                     '10.0.40.0/24','10.0.99.0/24']:
        fw.cmd(f'ip route add {net_cidr} via 10.0.1.2')

    # ── FED switch s2 (L3 gateway for all subnets) ──
    os.system('ifconfig s2 10.0.1.2/24 up')
    os.system('ip addr add 10.0.10.254/24 dev s2 2>/dev/null || true')
    os.system('ip addr add 10.0.20.254/24 dev s2 2>/dev/null || true')
    os.system('ip addr add 10.0.30.254/24 dev s2 2>/dev/null || true')
    os.system('ip addr add 10.0.40.254/24 dev s2 2>/dev/null || true')
    os.system('ip addr add 10.0.99.254/24 dev s2 2>/dev/null || true')
    os.system('ip route add default via 10.0.1.1')

    # ── Access switch IPs ──
    for sw, ip in [('s1','10.0.10.1/24'), ('s3','10.0.20.1/24'),
                   ('s4','10.0.30.1/24'), ('s5','10.0.40.1/24'),
                   ('s6','10.0.99.1/24')]:
        os.system(f'ifconfig {sw} {ip} up')

    # ── ISP host ──
    isp = net.get('isp')
    isp.cmd('ifconfig isp-eth0 10.0.0.0/31 up')
    isp.cmd('ip route add default via 10.0.0.1')

    # ── Access hosts ──
    for group in HOSTS.values():
        for name, ip in group.items():
            h = net.get(name)
            h.cmd(f'ifconfig {name}-eth0 {ip} up')
            gw = ip.rsplit('.',1)[0] + '.254'
            h.cmd(f'ip route add default via {gw}')

    # ── Servers ──
    for name, ip in SERVERS.items():
        h = net.get(name)
        h.cmd(f'ifconfig {name}-eth0 {ip} up')
        h.cmd('ip route add default via 10.0.99.254')

    # ── Monitor host ──
    mon = net.get('monitor')
    mon.cmd(f'ifconfig monitor-eth0 {MONITOR} up')
    mon.cmd('ip route add default via 10.0.99.254')


def config_iptables(net):
    info('*** Applying iptables RBAC on FW\n')
    fw = net.get('fw')
    fw.cmd('iptables -P FORWARD DROP')
    fw.cmd('iptables -F FORWARD')
    fw.cmd('iptables -F -t nat')
    fw.cmd('iptables -A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT')
    # Admin, Etud, Ensg → unrestricted
    for s in ['10.0.10.0/24','10.0.20.0/24','10.0.30.0/24']:
        fw.cmd(f'iptables -A FORWARD -s {s} -j ACCEPT')
    # Guest → block servers, allow internet
    fw.cmd('iptables -A FORWARD -s 10.0.40.0/24 -d 10.0.99.0/24 -j DROP')
    fw.cmd('iptables -A FORWARD -s 10.0.40.0/24 -j ACCEPT')
    # Servers ↔ Servers
    fw.cmd('iptables -A FORWARD -s 10.0.99.0/24 -d 10.0.99.0/24 -j ACCEPT')
    # ICMP
    fw.cmd('iptables -A FORWARD -p icmp -j ACCEPT')
    # NAT for internet access
    fw.cmd('iptables -t nat -A POSTROUTING -o fw-eth0 -j MASQUERADE')


def config_lag(net):
    info('*** Configuring 4-link LAG on FED\n')
    os.system('ovs-vsctl add-bond s2 lag_fw s2-eth0 s2-eth1 s2-eth2 s2-eth3 \
        -- set Port lag_fw bond_mode=balance-tcp lacp=active 2>/dev/null || true')


def config_sflow(net):
    info('*** Configuring sFlow\n')
    for sw in ['s1','s2','s3','s4','s5','s6']:
        os.system(f'ovs-vsctl -- --id=@sflow create sflow '
                  f'agent={sw} target="127.0.0.1:6343" '
                  f'header=128 sampling=64 polling=10 '
                  f'-- set bridge {sw} sflow=@sflow 2>/dev/null || true')


def start_services(net):
    info('*** Starting Web/Auth/Archive services\n')

    web = net.get('web')
    web.cmd("""mkdir -p /tmp/srv_web
cat > /tmp/srv_web/index.html << 'EOF'
<!DOCTYPE html><html><head><title>ISET Zaghouan</title>
<style>body{font-family:Arial;margin:40px;background:#1a1a2e;color:#eee;text-align:center}
h1{color:#e94560} .info{color:#4fc3f7}</style></head>
<body><h1>ISET Zaghouan</h1>
<div class="info">Institut Superieur des Etudes Technologiques de Zaghouan</div>
<p>Serveur Web (simulation cloud - https://isetzg.rnu.tn)</p></body></html>
EOF
cd /tmp/srv_web && nohup python3 -m http.server 80 > /dev/null 2>&1 &""")

    archive = net.get('archive')
    archive.cmd("""mkdir -p /tmp/srv_archive
echo 'Archives des releves de notes - ISET Zaghouan' > /tmp/srv_archive/README.txt
cd /tmp/srv_archive && nohup python3 -m http.server 8080 > /dev/null 2>&1 &""")

    auth = net.get('auth')
    auth.cmd("""nohup python3 -c '
import socket, time
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("", 1812))
with open("/tmp/auth.log","a") as f:
    while True:
        data, addr = s.recvfrom(4096)
        f.write(f"{time.ctime()} Auth from {addr[0]}:{addr[1]}\\n")
        f.flush()
' > /dev/null 2>&1 &""")


def build():
    setLogLevel('info')
    info('╔════════════════════════════════════╗\n'
         '║  ISET Zaghouan — Topology          ║\n'
         '╚════════════════════════════════════╝\n')

    net = Mininet(switch=OVSSwitch, link=TCLink, autoStaticArp=True)

    info('*** Adding switches\n')
    s0 = net.addSwitch('s0', failMode='standalone')  # ISP
    fw = net.addHost('fw')                           # Firewall
    s2 = net.addSwitch('s2', failMode='standalone')  # Fédérateur
    s1 = net.addSwitch('s1', failMode='standalone')  # Admin/Biblio
    s3 = net.addSwitch('s3', failMode='standalone')  # Etud/Lab12
    s4 = net.addSwitch('s4', failMode='standalone')  # Ensg/Techniciens
    s5 = net.addSwitch('s5', failMode='standalone')  # Guest/Lab14
    s6 = net.addSwitch('s6', failMode='standalone')  # Serveurs

    info('*** Adding hosts\n')
    net.addHost('isp')
    for group in HOSTS.values():
        for name in group:
            net.addHost(name)
    for name in SERVERS:
        net.addHost(name)
    net.addHost('monitor')

    info('*** Adding links\n')
    net.addLink(s0, fw, bw=BW)
    net.addLink(s0, net.get('isp'), bw=BW)
    for i in range(4):
        net.addLink(fw, s2, bw=BW)
    net.addLink(s2, s1, bw=BW)
    net.addLink(s2, s3, bw=BW)
    net.addLink(s2, s4, bw=BW)
    net.addLink(s2, s5, bw=BW)
    net.addLink(s2, s6, bw=BW)
    for sw_name, group in [('s1', HOSTS['admin']), ('s3', HOSTS['etud']),
                           ('s4', HOSTS['ensg']), ('s5', HOSTS['guest'])]:
        for name in group:
            net.addLink(net.get(sw_name), net.get(name), bw=BW)
    for name in SERVERS:
        net.addLink(s6, net.get(name), bw=BW)
    net.addLink(s6, net.get('monitor'), bw=BW)

    info('*** Starting network\n')
    net.start()
    sleep(3)

    # Full configuration
    config_network(net)
    config_iptables(net)
    config_lag(net)
    config_sflow(net)
    start_services(net)

    info('\n════════════════════════════════════\n')
    info('  ISET Zaghouan — NETWORK READY\n')
    info('════════════════════════════════════\n')
    info(f'  Subnets: ISP={NET["isp"]}, Admin={NET["s1"]}, Etud={NET["s2"]},\n')
    info(f'           Ensg={NET["s3"]}, Guest={NET["s4"]}, Serveurs={NET["srv"]}\n')
    info('  Gateways: .254 sur chaque sous-reseau (via FED s2)\n')
    info('  FW: 10.0.1.1/24 (iptables RBAC + NAT)\n')
    info('  LAG: 4 liens FW↔FED (balance-tcp, LACP)\n')

    # Keep running
    try:
        while True:
            sleep(60)
    except KeyboardInterrupt:
        info('*** Stopping network\n')
        net.stop()


if __name__ == '__main__':
    build()
