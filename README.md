# Cisco Lab Network Automation

Python and Netmiko scripts to automate config backups, health checks, and Syslog/SNMPv3 deployment across a 5-node Cisco Modeling Labs (CML) topology

## Topology

| Device | Role | Management IP | Source Interface | SNMPv3 Mode |
| :--- | :--- | :--- | :--- | :--- |
| **R1** | Core Router | `10.10.255.1` | `Loopback0` | `authPriv` (SHA / AES-128) |
| **R2** | Core Router | `10.10.255.2` | `Loopback0` | `authPriv` (SHA / AES-128) |
| **DSW1** | Distribution Switch | `10.10.255.3` | `Loopback0` | `authNoPriv` (SHA) |
| **DSW2** | Distribution Switch | `10.10.255.4` | `Loopback0` | `authNoPriv` (SHA) |
| **ASW1** | Access Switch | `10.10.99.4` | `Vlan99` | `authNoPriv` (SHA) |

- **Network:** Single-area OSPF (`Area 0`), inter-VLAN routing with SVIs (`VLAN 10`, `20`, `99`, `999`), LACP EtherChannel (`Port-channel1`), and SSHv2
- **Management Server:** Ubuntu Linux (`192.168.186.131`) running `rsyslog` (UDP 514) and `snmpget`

## Scripts

- **`backup_lab.py`** — Pulls running configs over SSH and saves timestamped `.cfg` backups locally.
- **`validate_lab.py`** — Checks interface `up/up` states, `FULL` OSPF neighbors, and active VLANs across all devices
- **`push_monitoring.py`** — Pushes Syslog and SNMPv3 configs from `inventory.yaml` (`authPriv` on routers, `authNoPriv` on switches since the L2 image doesn't support SNMP encryption)

> **Note:** Device IPs, SSH credentials, and SNMP keys are pulled from a local `inventory.yaml` file that's excluded. See `inventory.example.yaml` for the format that was followed