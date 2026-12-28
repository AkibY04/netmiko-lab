import sys
import yaml
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException, NetmikoAuthenticationException

FILEPATH = "inventory.yaml"

EXPECTED = {
    "R1": {
        "interfaces": ["Ethernet0/0", "Ethernet0/1", "Ethernet0/2", "Ethernet0/3", "Loopback0"],
        "ospfNeighbors": ["10.10.255.2", "10.10.255.3", "10.10.255.4"],
        "vlans": {},
    },
    "R2": {
        "interfaces": ["Ethernet0/1", "Ethernet0/2", "Ethernet0/3", "Loopback0"],
        "ospfNeighbors": ["10.10.255.1", "10.10.255.3", "10.10.255.4"],
        "vlans": {},
    },
    "DSW1": {
        "interfaces": [
            "Ethernet0/0", "Ethernet0/1", "Ethernet0/2", "Ethernet0/3",
            "Ethernet1/0", "Port-channel1", "Loopback0", "Vlan10", "Vlan20", "Vlan99",
        ],
        "ospfNeighbors": ["10.10.255.1", "10.10.255.2"],
        "vlans": {"10": "USERS", "20": "SERVERS", "99": "MGMT", "999": "NATIVE"},
    },
    "DSW2": {
        "interfaces": [
            "Ethernet0/0", "Ethernet0/1", "Ethernet0/2", "Ethernet0/3",
            "Ethernet1/0", "Port-channel1", "Loopback0", "Vlan10", "Vlan20", "Vlan99",
        ],
        "ospfNeighbors": ["10.10.255.1", "10.10.255.2"],
        "vlans": {"10": "USERS", "20": "SERVERS", "99": "MGMT", "999": "NATIVE"},
    },
    "ASW1": {
        "interfaces": ["Ethernet0/0", "Ethernet0/1", "Vlan99"],
        "ospfNeighbors": [],
        "vlans": {"10": "USERS", "20": "SERVERS", "99": "MGMT", "999": "NATIVE"},
    }
}

def loadInventory(filePath):
    with open(filePath, "r") as file:
        return yaml.safe_load(file)

def checkInterfaces(output, expectedInterfaces):
    statusMap = {}
    for line in output.splitlines():
        parts = line.split()
        if len(parts) >= 6 and parts[-1] in ("up", "down"):
            statusMap[parts[0]] = f"{parts[-2]}/{parts[-1]}"

    failures = []
    for intf in expectedInterfaces:
        state = statusMap.get(intf, "missing")
        if state != "up/up":
            failures.append(f"{intf} is {state} (expected up/up)")
    return failures

def checkOspf(output, expectedNeighbors):
    fullNeighbors = set()
    for line in output.splitlines():
        parts = line.split()
        if len(parts) >= 3 and "FULL" in parts[2]:
            fullNeighbors.add(parts[0])

    failures = []
    for neighborId in expectedNeighbors:
        if neighborId not in fullNeighbors:
            failures.append(f"OSPF neighbor {neighborId} not FULL")
    return failures

def checkVlans(output, expectedVlans):
    activeVlans = {}
    for line in output.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[0].isdigit():
            activeVlans[parts[0]] = (parts[1], parts[2])

    failures = []
    for vlanId, vlanName in expectedVlans.items():
        if vlanId not in activeVlans:
            failures.append(f"VLAN {vlanId} ({vlanName}) missing")
        else:
            actualName, status = activeVlans[vlanId]
            if status != "active":
                failures.append(f"VLAN {vlanId} status is {status} (expected active)")
            if actualName != vlanName:
                failures.append(f"VLAN {vlanId} named {actualName} (expected {vlanName})")
    return failures

def validateLab():
    inventory = loadInventory(FILEPATH)
    defaults = inventory["defaults"]
    devices = inventory["devices"]
    totalFailures = 0

    for deviceName, deviceData in devices.items():
        deviceParams = {**defaults, **deviceData}
        expected = EXPECTED.get(deviceName, {})
        print(f"\n=== Auditing {deviceName} ({deviceParams['host']}) ===")

        try:
            with ConnectHandler(**deviceParams) as connection:
                # 1. Interface Check
                intfOutput = connection.send_command("show ip interface brief")
                intfFailures = checkInterfaces(intfOutput, expected.get("interfaces", []))
                if not intfFailures:
                    print(f"  [PASS] Interfaces ({len(expected.get('interfaces', []))} verified up/up)")
                else:
                    for err in intfFailures:
                        print(f"  [FAIL] Interface: {err}")
                    totalFailures += len(intfFailures)

                # 2. OSPF Check (skip Layer 2 access switches)
                expectedNeighbors = expected.get("ospfNeighbors", [])
                if expectedNeighbors:
                    ospfOutput = connection.send_command("show ip ospf neighbor")
                    ospfFailures = checkOspf(ospfOutput, expectedNeighbors)
                    if not ospfFailures:
                        print(f"  [PASS] OSPF Neighbors ({len(expectedNeighbors)} FULL)")
                    else:
                        for err in ospfFailures:
                            print(f"  [FAIL] OSPF: {err}")
                        totalFailures += len(ospfFailures)

                # 3. VLAN Check (skip routers)
                expectedVlans = expected.get("vlans", {})
                if expectedVlans:
                    vlanOutput = connection.send_command("show vlan brief")
                    vlanFailures = checkVlans(vlanOutput, expectedVlans)
                    if not vlanFailures:
                        print(f"  [PASS] VLANs ({', '.join(expectedVlans.keys())} active)")
                    else:
                        for err in vlanFailures:
                            print(f"  [FAIL] VLAN: {err}")
                        totalFailures += len(vlanFailures)

        except NetmikoAuthenticationException:
            print(f"  [FAIL] Authentication failed for {deviceName}")
            totalFailures += 1
        except NetmikoTimeoutException:
            print(f"  [FAIL] Connection timed out for {deviceName}")
            totalFailures += 1
        except Exception as err:
            print(f"  [FAIL] Unexpected error on {deviceName}: {err}")
            totalFailures += 1

    print("\n" + "=" * 45)
    if totalFailures == 0:
        print("RESULT: ALL CHECKS PASSED (0 failures)")
        sys.exit(0)
    else:
        print(f"RESULT: VALIDATION FAILED ({totalFailures} issue(s) found)")
        sys.exit(1)


if __name__ == "__main__":
    validateLab()