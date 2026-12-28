import os
import yaml
from datetime import datetime
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException, NetmikoAuthenticationException

FILEPATH = "inventory.yaml"

def loadInventory(filePath):
    with open(filePath, "r") as file:
        return yaml.safe_load(file)

def backupDevice():
    inventory = loadInventory(FILEPATH)
    defaults = inventory["defaults"]
    devices = inventory["devices"]

    time = datetime.now().strftime("%Y%m%d_%H%M%S")
    backupDirectory = os.path.join("backups", time)
    os.makedirs(backupDirectory, exist_ok=True)

    for deviceName, deviceData in devices.items():
        deviceParams = {**defaults, **deviceData}
        print(f"Connecting to {deviceName} ({deviceParams['host']})")

        try:
            with ConnectHandler(**deviceParams) as connection:
                runningConfig = connection.send_command("show running-config")
                ospfSummary = connection.send_command("show ip ospf neighbor")

                backupFile = os.path.join(backupDirectory, f"{deviceName}.cfg")
                with open(backupFile, "w") as outFile:
                    outFile.write(runningConfig)

                print(f"{deviceName}: Backup saved to {backupFile}")
                print(f"\nOSPF Neighbors:{ospfSummary}\n" + "-" * 50)

        except NetmikoAuthenticationException:
            print(f"{deviceName}: Authentication failed")
        except NetmikoTimeoutException:
            print(f"{deviceName}: Connection timed out")
        except Exception as e:
            print(f"{deviceName}: An unexpected error occurred: {e}")


if __name__ == "__main__":
    backupDevice()
