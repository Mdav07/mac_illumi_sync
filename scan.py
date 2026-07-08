import asyncio
from bleak import BleakScanner

async def scan_by_proximity():
    print("Searching for closest devices... Bring your light controller near your Mac.")
    print("Press Ctrl+C to stop scanning.\n")
    
    # Callback function that triggers every time a BLE advertisement is detected
    def callback(device, advertising_data):
        # FIX: Access rssi from advertising_data instead of device
        if advertising_data.rssi > -70:
            name = device.name if device.name else "Unknown Device"
            if(name != "iPhone"):
                print(f"RSSI: {advertising_data.rssi} dBm | Name: {name} | UUID: {device.address}")

    # Set up a continuous scanner using the callback
    scanner = BleakScanner(callback)
    await scanner.start()
    
    # Keep running until manually stopped
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\nScanning stopped.")
    finally:
        await scanner.stop()

if __name__ == "__main__":
    asyncio.run(scan_by_proximity())