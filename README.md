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

## Setup & Usage

1. **Install dependencies:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure your inventory:**
   ```bash
   cp inventory.example.yaml inventory.yaml
   ```
   Fill in your device IPs and credentials in `inventory.yaml` (ignored by Git).

3. **Run the scripts:**
   ```bash
   python push_monitoring.py
   python validate_lab.py
   python backup_lab.py
   ```

4. **Test SNMPv3 polling:**
   ```bash
   # Router (authPriv)
   snmpget -v3 -l authPriv -u netops_snmp -a SHA -A <AUTH_PASS> -x AES -X <PRIV_PASS> 10.10.255.1 1.3.6.1.2.1.1.5.0

   # Switch (authNoPriv)
   snmpget -v3 -l authNoPriv -u netops_snmp -a SHA -A <AUTH_PASS> 10.10.99.4 1.3.6.1.2.1.1.5.0
   ```