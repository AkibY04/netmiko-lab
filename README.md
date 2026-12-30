# Cisco Lab Network Automation

Python and Netmiko scripts to automate config backups, health checks, and Syslog/SNMPv3 deployment across a 5-node Cisco Modeling Labs (CML) topology

## Topology

![Lab Topology](docs/topology.png)

| Device | Role | Management IP | Source Interface | 
| :--- | :--- | :--- | :--- | 
| **R1** | Core Router | `10.10.255.1` | `Loopback0` | 
| **R2** | Core Router | `10.10.255.2` | `Loopback0` | 
| **DSW1** | Distribution Switch | `10.10.255.3` | `Loopback0` | 
| **DSW2** | Distribution Switch | `10.10.255.4` | `Loopback0` | 
| **ASW1** | Access Switch | `10.10.99.4` | `Vlan99` | 

- **External & Management:** An Ubuntu server (`192.168.186.131`) sits outside CML running the Netmiko scripts, `rsyslog` (UDP 514), and `snmpget`. `EXT-CONN` bridges the lab to that `192.168.186.0/24` network, and `EXT-SW` (an unmanaged L2 switch) connects both core routers to it
- **Core (`R1`, `R2`):** Route SSH, SNMPv3, and Syslog traffic between the external management network and the internal lab over single-area OSPF (`Area 0`)
- **Distribution (`DSW1`, `DSW2`):** Handle inter-VLAN routing via SVIs (`VLAN 10`, `20`, `99`, `999`) and peer across an LACP EtherChannel (`Port-channel1`)
- **Access (`ASW1`):** Dual-homed to `DSW1` and `DSW2` via 802.1Q trunks and managed over `Vlan99`

## Scripts

- **`backup_lab.py`** — Pulls running configs over SSH and saves timestamped `.cfg` backups locally.
- **`validate_lab.py`** — Checks interface `up/up` states, `FULL` OSPF neighbors, and active VLANs across all devices
- **`push_monitoring.py`** — Pushes Syslog and SNMPv3 configs from `inventory.yaml` 

> **Note:** Device IPs, SSH credentials, and SNMP keys are pulled from a local `inventory.yaml` file that's excluded. See `inventory.example.yaml` for the format used