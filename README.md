# ISET Zaghouan – Network Infrastructure, Security & Monitoring

A network infrastructure engineering project focused on designing, deploying, securing, and monitoring a segmented network environment for the Higher Institute of Technological Studies of Zaghouan (ISET Zaghouan).

The project uses network virtualization, automated configuration, traffic management, and monitoring tools to simulate an institutional network infrastructure.

## Overview

The project aims to build a structured and secure network architecture that separates institutional departments, controls communication between network segments, and provides centralized infrastructure monitoring.

The simulated infrastructure includes:
- An ISP connection and an edge firewall.
- A Layer 3 distribution switch.
- Four segmented VLANs for different institutional departments.
- A dedicated server network.
- Link aggregation for improved network redundancy and capacity.
- Centralized monitoring and traffic analysis.

## Network Architecture

The simulated network follows a hierarchical architecture:

```text
                     ISP
                      |
                 Edge Firewall
                   (iptables)
                      |
                4-Link LAG
                      |
              Layer 3 Distribution
                  (Open vSwitch)
                      |
        +-------------+-------------+
        |             |             |
     VLAN 10       VLAN 20       VLAN 30
     Admin         Students      Staff
        |             |             |
        +-------------+-------------+
                      |
                   VLAN 40
                    Guests
                      |
                Server Network
                  VLAN 99
                      |
          Web | Authentication | Archive
```

### Network Segmentation

| Network | Subnet | Purpose |
|---|---|---|
| Admin / Library | 10.0.10.0/24 | Administrative services |
| Students | 10.0.20.0/24 | Student network |
| Staff / Technicians | 10.0.30.0/24 | Teaching and technical staff |
| Guests | 10.0.40.0/24 | Guest access |
| Servers | 10.0.99.0/24 | Centralized services |

Each network has its own IP addressing scheme and gateway.

## Key Features

### 1. Network Virtualization and Configuration
- Network topology simulation using Mininet.
- Virtual switching with Open vSwitch (OVS).
- Layer 3 routing and IP addressing.
- Static route configuration.
- Separation of institutional departments into dedicated networks.

### 2. Network Security
- Firewall implementation using iptables.
- Access control between network segments.
- Restricted guest access to internal resources.
- Traffic filtering and forwarding policies.

### 3. Link Aggregation
- Configuration of a four-link aggregation between the firewall and distribution switch.
- IEEE 802.3ad (LACP) bonding.
- Improved link capacity and redundancy.

### 4. Network Monitoring
- Prometheus for metrics collection.
- Grafana for monitoring dashboards and visualization.
- Open vSwitch port statistics collection.
- sFlow configuration for network traffic monitoring.
- Alert configuration and alert retrieval.

### 5. Automation and Testing
- Automated deployment using Bash scripts.
- Network configuration and orchestration using Python.
- SSH key-based authentication setup.
- Inter-VLAN traffic generation.
- Connectivity and security validation.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Network topology and automation |
| Bash | Deployment automation |
| Mininet | Network emulation |
| Open vSwitch | Virtual switching |
| Linux | Network configuration and administration |
| iptables | Firewall and access control |
| Prometheus | Metrics collection |
| Grafana | Monitoring and visualization |
| sFlow | Network traffic monitoring |
| Paramiko | SSH automation |

## Project Structure

```text
Projet-d-integration/
│
├── docs/                  # Project documentation
│
├── monitoring/            # Monitoring configuration and components
│
├── topo.py                # Network topology and configuration
│
├── run_automation.sh      # Automated deployment script
│
├── setup_ssh.py           # SSH key configuration
│
├── traffic_gen.py         # Inter-VLAN traffic generation
│
└── check_alert.py         # Prometheus alert retrieval
```

## Deployment

The deployment script organizes the infrastructure setup into eight phases:

| Phase | Description |
|---|---|
| 1 | Initialize the Mininet network topology |
| 2 | Configure and verify IP addressing and routing |
| 3 | Verify firewall and access control policies |
| 4 | Configure and verify link aggregation |
| 5 | Deploy Prometheus and Grafana monitoring |
| 6 | Verify network services |
| 7 | Configure and verify sFlow |
| 8 | Validate connectivity and security policies |

### Run the deployment

Clone the repository:

```bash
git clone https://github.com/StarryMaha/Projet-d-integration.git

cd Projet-d-integration
```

Run the complete deployment:

```bash
sudo bash run_automation.sh all
```

You can also execute individual phases:

```bash
sudo bash run_automation.sh network
sudo bash run_automation.sh routing
sudo bash run_automation.sh security
sudo bash run_automation.sh lag
sudo bash run_automation.sh monitoring
sudo bash run_automation.sh services
sudo bash run_automation.sh sflow
sudo bash run_automation.sh validate
```

**Note:** Deployment requires a properly configured Linux environment with the necessary networking and monitoring dependencies. Review the configuration files and adapt interfaces, IP addresses, and service settings to your environment before execution.

## Project Objectives

- Design a structured institutional network architecture.
- Implement network segmentation and controlled inter-network communication.
- Apply firewall policies to improve infrastructure security.
- Automate network deployment and configuration.
- Monitor network performance and infrastructure metrics.
- Test connectivity and access control through simulated traffic.

## Disclaimer

This project is intended for educational and experimental purposes. It simulates an institutional network environment and should be adapted and security-reviewed before any production deployment.
