#!/usr/bin/env python3
"""Traffic Generator for ISET Zaghouan — generates inter-VLAN traffic."""

import subprocess, time, random, threading, sys

HOSTS_ALL = [f'admin{i}' for i in range(1,5)] + \
            [f'etud{i}'  for i in range(1,5)] + \
            [f'ensg{i}'  for i in range(1,5)] + \
            [f'guest{i}' for i in range(1,8)]

TRAFFIC_MATRIX = {
    'admin1': ['10.0.20.11', '10.0.30.11', '10.0.99.10', '10.0.99.30'],
    'admin2': ['10.0.30.11', '10.0.99.10'],
    'etud1':  ['10.0.10.11', '10.0.30.11', '10.0.99.10', '10.0.99.30'],
    'etud2':  ['10.0.99.10', '10.0.99.20'],
    'ensg1':  ['10.0.10.11', '10.0.20.11', '10.0.99.10', '10.0.99.30'],
    'ensg2':  ['10.0.99.10', '10.0.99.20'],
    'guest1': ['10.0.99.10'],
    'guest2': ['10.0.99.10'],
}

def ping_loop(src, dst, count, delay):
    size = random.randint(64, 1400)
    try:
        subprocess.run(
            ['ping', '-c', str(count), '-s', str(size), '-W', '1', dst],
            capture_output=True, timeout=10)
    except: pass
    time.sleep(delay)

def http_gen():
    while True:
        try:
            subprocess.run(['curl', '-s', '-m', '2', 'http://10.0.99.10:80/'],
                          capture_output=True, timeout=5)
        except: pass
        time.sleep(random.uniform(1, 5))

def traffic_gen():
    while True:
        for src, dsts in TRAFFIC_MATRIX.items():
            for dst in dsts:
                t = threading.Thread(target=ping_loop,
                    args=(src, dst, random.randint(1,3), random.uniform(0.3, 1.5)),
                    daemon=True)
                t.start()
        time.sleep(random.uniform(0.3, 1.5))

if __name__ == '__main__':
    print('Traffic Generator started — generating inter-VLAN traffic...')
    t1 = threading.Thread(target=traffic_gen, daemon=True)
    t2 = threading.Thread(target=http_gen, daemon=True)
    t1.start(); t2.start()
    try:
        while True: time.sleep(60)
    except KeyboardInterrupt:
        print('Stopped.')
