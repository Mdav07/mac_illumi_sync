import asyncio
import numpy as np
import mss
from bleak import BleakClient

# Your Mac's specific UUID for the DMRRBA-001 controller
DEVICE_UUID = "YOUR_MACOS_DEVICE_UUID_HERE" # Run scan.py to find this
CHARACTERISTIC_UUID = "6e400002-b5a3-f393-e0a9-e50e24dcca9e"

def get_average_screen_color():
    """Captures the primary monitor and calculates the dominant RGB value."""
    with mss.MSS() as sct:
        # Grab the primary monitor (index 1)
        monitor = sct.monitors[1]
        img = sct.grab(monitor)
        
        # Convert to numpy array and strip the alpha channel
        img_arr = np.array(img)[:, :, :3]
        
        # Calculate average color (mss captures in BGR, so we swap to RGB)
        avg_bgr = np.mean(img_arr, axis=(0, 1))
        return int(avg_bgr[2]), int(avg_bgr[1]), int(avg_bgr[0])

async def sync_lights():
    print(f"Connecting to {DEVICE_UUID}...")
    try:
        async with BleakClient(DEVICE_UUID) as client:
            print("Connected successfully!")
            
            # Step 1: Force the lights ON using the dictionary's 'open' command
            print("Sending Power ON command...")
            power_on_payload = bytearray.fromhex("5A010201")
            await client.write_gatt_char(CHARACTERISTIC_UUID, power_on_payload, response=False)
            await asyncio.sleep(0.5)

            # Step 2: Enter the real-time screen sync loop
            print("Starting screen sync! Play a colorful video. Press Ctrl+C to stop.")
            while True:
                r, g, b = get_average_screen_color()
                
                # Construct the proprietary payload: Header (5A 07 01) + R + G + B
                payload = bytearray([0x5A, 0x07, 0x01, r, g, b])
                
                # Blast the payload to the UART mailbox
                await client.write_gatt_char(CHARACTERISTIC_UUID, payload, response=False)
                
                # A 0.1s delay yields roughly 10 updates per second
                await asyncio.sleep(0.1)

    except Exception as e:
        print(f"Connection failed or interrupted: {e}")

if __name__ == "__main__":
    # Ensure the script handles graceful exits
    try:
        asyncio.run(sync_lights())
    except KeyboardInterrupt:
        print("\nSync stopped by user.")