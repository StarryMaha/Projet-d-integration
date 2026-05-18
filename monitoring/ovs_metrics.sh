#!/bin/bash
OUT=/var/lib/prometheus/node-exporter
mkdir -p $OUT
chmod 755 $OUT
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
