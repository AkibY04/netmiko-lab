import yaml
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException, NetmikoAuthenticationException

FILEPATH = "inventory.yaml"

def loadInventory(filePath):
    with open(filePath, "r") as file:
        return yaml.safe_load(file)

def pushMonitoring():
    inventory = loadInventory(FILEPATH)
    defaults = inventory["defaults"]
    devices = inventory["devices"]
    monitoring = inventory["monitoring"]

    ubuntuIp = monitoring["syslog_server"]
    snmpGroup = monitoring["snmp_group"]
    snmpUser = monitoring["snmp_user"]
    snmpAuthPass = monitoring["snmp_auth_pass"]
    snmpPrivPass = monitoring["snmp_priv_pass"]

    for deviceName, deviceData in devices.items():
        deviceParams = {**defaults, **deviceData}
        sourceIntf = "Vlan99" if deviceName == "ASW1" else "Loopback0"
        isRouter = deviceName in ("R1", "R2")

        if isRouter:
            snmpCommands = [
                f"snmp-server group {snmpGroup} v3 priv",
                f"snmp-server user {snmpUser} {snmpGroup} v3 auth sha {snmpAuthPass} priv aes 128 {snmpPrivPass}",
                f"snmp-server trap-source {sourceIntf}",
                f"snmp-server host {ubuntuIp} version 3 priv {snmpUser}",
            ]
        else:
            snmpCommands = [
                "system mode insecure",
                f"snmp-server group {snmpGroup} v3 auth",
                f"snmp-server user {snmpUser} {snmpGroup} v3 auth sha {snmpAuthPass}",
                f"snmp-server trap-source {sourceIntf}",
                f"snmp-server host {ubuntuIp} version 3 auth {snmpUser}",
            ]

        commands = [
            "service timestamps log datetime msec",
            f"logging host {ubuntuIp}",
            f"logging source-interface {sourceIntf}",
            "logging trap informational",
            *snmpCommands,
            "snmp-server enable traps ospf state-change",
        ]

        print(f"[*] Pushing monitoring config to {deviceName} ({deviceParams['host']})...")
        try:
            with ConnectHandler(**deviceParams) as connection:
                output = connection.send_config_set(commands)
                if "%" in output:
                    print(f"[!] {deviceName} CLI warning:\n{output}")
                connection.save_config()
                print(f"[+] {deviceName}: Applied & saved to startup-config\n")
        except (NetmikoAuthenticationException, NetmikoTimeoutException) as err:
            print(f"[!] {deviceName}: Connection failed -> {err}")
        except Exception as err:
            print(f"[!] {deviceName}: Unexpected error -> {err}")


if __name__ == "__main__":
    pushMonitoring()