import asyncio
import numpy as np
import mss
import colorsys
from bleak import BleakClient

# Your Mac's specific UUID for the DMRRBA-001 controller
DEVICE_UUID = "YOUR_MACOS_DEVICE_UUID_HERE" # Run scan.py to find this
CHARACTERISTIC_UUID = "6e400002-b5a3-f393-e0a9-e50e24dcca9e"

# --- TUNING PARAMETERS ---
# 1.0 = Instant reaction (Harsh on fast cuts)
# 0.1 = Very sluggish (Lags behind the video)
# 0.3 to 0.5 is the sweet spot for smooth, cinematic transitions
SMOOTHING_FACTOR = 0.5 

def get_optimized_screen_color():
    """Captures the screen borders and calculates a vibrancy-boosted average."""
    with mss.MSS() as sct:
        monitor = sct.monitors[1]
        
        # Grab the screen and strip the alpha channel
        img = np.array(sct.grab(monitor))[:, :, :3]
        
        # 1. PERFORMANCE: Downsample the array by 10x to process instantly
        small_img = img[::10, ::10]
        height, width, _ = small_img.shape
        
        # 2. EDGE EXTRACTION: Define the outer 15% border
        border_y = int(height * 0.15)
        border_x = int(width * 0.15)
        
        top = small_img[:border_y, :]
        bottom = small_img[-border_y:, :]
        left = small_img[border_y:-border_y, :border_x]
        right = small_img[border_y:-border_y, -border_x:]
        
        # Combine all edge pixels into one flat array
        edges = np.concatenate([
            top.reshape(-1, 3), 
            bottom.reshape(-1, 3), 
            left.reshape(-1, 3), 
            right.reshape(-1, 3)
        ])
        
        # 3. MATH: Average the edges (mss captures in BGR)
        avg_bgr = np.mean(edges, axis=0)
        b, g, r = avg_bgr[0]/255.0, avg_bgr[1]/255.0, avg_bgr[2]/255.0
        
        # 4. VIBRANCY BOOST: Convert to HSV to boost saturation
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        
        # Push the saturation up by 50% and brightness up by 20%
        s = min(1.0, s * 1.5) 
        v = min(1.0, v * 1.2)
        
        # Convert back to standard RGB integers
        r_out, g_out, b_out = colorsys.hsv_to_rgb(h, s, v)
        return int(r_out * 255), int(g_out * 255), int(b_out * 255)

async def sync_lights():
    print(f"Connecting to {DEVICE_UUID}...")
    try:
        async with BleakClient(DEVICE_UUID) as client:
            print("Connected successfully!")
            
            print("Sending Power ON command...")
            power_on_payload = bytearray.fromhex("5A010201")
            await client.write_gatt_char(CHARACTERISTIC_UUID, power_on_payload, response=False)
            await asyncio.sleep(0.5)

            print("Starting smoothed screen sync! Press Ctrl+C to stop.")
            
            # State tracker for our temporal dampening
            current_color = None 
            
            while True:
                # Get the raw target color from the screen
                target_r, target_g, target_b = get_optimized_screen_color()
                
                # Initialize state on the very first frame
                if current_color is None:
                    current_color = (target_r, target_g, target_b)
                else:
                    # Retrieve the physical state of the lights from the previous loop
                    prev_r, prev_g, prev_b = current_color
                    
                    # Exponential Moving Average: Blend target with previous state
                    smooth_r = int((target_r * SMOOTHING_FACTOR) + (prev_r * (1.0 - SMOOTHING_FACTOR)))
                    smooth_g = int((target_g * SMOOTHING_FACTOR) + (prev_g * (1.0 - SMOOTHING_FACTOR)))
                    smooth_b = int((target_b * SMOOTHING_FACTOR) + (prev_b * (1.0 - SMOOTHING_FACTOR)))
                    
                    # Update our state tracker
                    current_color = (smooth_r, smooth_g, smooth_b)
                
                # Construct payload using the smoothed color values
                payload = bytearray([0x5A, 0x07, 0x01, current_color[0], current_color[1], current_color[2]])
                
                await client.write_gatt_char(CHARACTERISTIC_UUID, payload, response=False)
                await asyncio.sleep(0.1)

    except Exception as e:
        print(f"Connection failed or interrupted: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(sync_lights())
    except KeyboardInterrupt:
        print("\nSync stopped by user.")