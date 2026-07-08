import asyncio
from bleak import BleakClient

DEVICE_UUID = "YOUR_MACOS_DEVICE_UUID_HERE" # Run scan.py to find this

async def explore_and_test():
    print(f"Connecting to {DEVICE_UUID} to map services...")
    try:
        async with BleakClient(DEVICE_UUID) as client:
            print("Connected! Dumping internal BLE structure:\n")
            
            target_char = None
            for service in client.services:
                print(f"[Service] {service.uuid}")
                for char in service.characteristics:
                    props = ",".join(char.properties)
                    print(f"  └── [Char] {char.uuid} ({props})")
                    
                    # Check for the actual ELK-BLEDOM control endpoints
                    if "fff3" in char.uuid.lower() or "ffe1" in char.uuid.lower() or "fff4" in char.uuid.lower():
                        target_char = char.uuid
                        
            print("\n" + "="*45 + "\n")
            
            if target_char:
                print(f"Found the actual RGB control mailbox: {target_char}")
                print("Firing standard Red payload...")
                
                payload = bytearray([0x7e, 0x07, 0x05, 0x03, 0xff, 0x00, 0x00, 0x10, 0xef])
                await client.write_gatt_char(target_char, payload, response=False)
                
                print("Payload sent. Check the lights.")
            else:
                print("Could not find the standard FFF3/FFE1 control characteristic.")
    except Exception as e:
        print(f"Connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(explore_and_test())