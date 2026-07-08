# Illumi-Sync: Mac to BLE LED Ambilight

A real-time Python engine that syncs your macOS screen colors to generic, budget Bluetooth LED strips (specifically the Illumi/Nexillumi `DMRRBA-001` controllers).

By leveraging ultra-fast screen capture (`mss`), matrix math (`numpy`), and the native macOS CoreBluetooth stack (`bleak`), this script achieves zero-lag ambient lighting without requiring an external bridge or smart home hub.

## The Reverse Engineering Process

Most budget Bluetooth LED strips use a standardized generic protocol (like the `7E...EF` ELK-BLEDOM format or the `56...AA` Triones format). However, this specific `DMRRBA-001` hardware rejected all standard payloads and handshakes. 

Because the native Illumi app relies on iOS/Android Bluetooth stacks, live-sniffing the BLE traffic over the air was unviable without dedicated hardware sniffers.

To crack the protocol, the system was reverse-engineered via static analysis:
1. **Extraction:** Downloaded and extracted the Android `.xapk` / `.apk` package for the Illumi Home app.
2. **Decompilation:** Processed the core binaries using `jadx` to reconstruct the Java source code.
3. **Trace Route:** Mapped the Nordic UART Service (`6e400001-...`) to the specific RX characteristic (`...0002`).
4. **Protocol Discovery:** Located the `BleInstructionSet.java` dictionary. It revealed that the hardware completely ignores standard ELK-BLEDOM checksums and instead uses a proprietary, unencrypted `5A` header protocol.

### The Proprietary Protocol (BLEDDM/MELK Variant)
The controller expects a raw hex string constructed by concatenating a command header directly with the hex values.

* **Power ON:** `5A 01 02 01`
* **Power OFF:** `5A 01 02 00`
* **Set RGB Color:** `5A 07 01 [R] [G] [B]` (e.g., Red is `5A 07 01 FF 00 00`)

## Installation & Setup

**1. Clone the repository and setup your environment:**
```bash
git clone [https://github.com/YOUR_USERNAME/illumi-sync.git](https://github.com/YOUR_USERNAME/illumi-sync.git)
cd illumi-sync
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```
**2. Find your local Mac UUID:**
Because macOS CoreBluetooth masks raw hardware MAC addresses for privacy, you need to find the specific UUID your Mac assigned to the light strip.

Plug in your LED strip.

Run python scan.py.

Bring the controller near your Mac and copy the UUID associated with the strongest signal (usually named DMRRBA-001 or Unknown Device).

**3. Configure and Run:**

Open sync.py and paste your UUID into the DEVICE_UUID variable.

Run the engine:
```bash
python sync.py
```
Note: macOS will prompt you to grant your Terminal/IDE both Bluetooth and Screen Recording permissions upon first execution.

## Limitations
The controller can only maintain one active BLE connection at a time. You must force-close the mobile app on your iPhone/Android before running this script, or the Mac connection will be rejected.