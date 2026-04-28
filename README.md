# S1D15103 Logic 2 High-Level Analyzer Extension

## Overview
This extension is a Logic 2 High-Level Analyzer for the **S1D15103** LCD driver using the **3-wire 9-bit serial interface (SPI)**.

It decodes each **9-bit word** as:
- **1st bit:** `A0`
- **Next 8 bits:** `D7..D0`

Interpretation:
- `A0 = 0` → **Command**
- `A0 = 1` → **Parameter**
- After `WRRAM`, `A0 = 1` bytes are treated as **Display Data** until `XCS` is deasserted.

## Device Notes
The S1D15103 supports:
- **3-wire serial interface (SPI)**
- **2-wire serial interface (I2C)**

For this extension, the target mode is:
- **IFS = "L"**
- **3-wire 9-bit serial interface**

The device uses:
- **XCS** for chip select
- **SCL** for serial clock
- **SDI** for serial data input

When **XCS = Low**, the IC is active and accessible.
When **XCS = High**, the IC is inactive, `SCL` input is disabled, and the serial interface counter is reset.

## Supported Decode Behavior
The analyzer decodes traffic into:
- `CMD`
- `PARAM`
- `DATA`

Typical command handling includes:
- `DISON`
- `DISOFF`
- `DISSET`
- `DISSTLIN`
- `PASET`
- `CASET`
- `WRRAM`
- `DRVSET`
- `DISLINSET`
- `PWRCTL`
- `SWRST`

After `WRRAM`, parameter/data bytes are shown as display RAM data until chip select is released.

## Display RAM Notes
The S1D15103 contains display data RAM with:
- **80 × 4 bits = 320 bits**
- **80 segment outputs**
- **4 common outputs**

Display data is stored in **8-bit units** from **D7 (MSB) to D0 (LSB)**.

## Files in the Extension
- `extension.json` — Logic 2 extension manifest
- `HighLevelAnalyzer.py` — Python analyzer implementation

## Installation
1. Extract the extension archive.
2. Copy the extension folder into the Logic 2 High-Level Analyzer extensions directory.
3. Restart Logic 2.
4. Add the analyzer from the Logic 2 UI.

## Expected Signals
Configure the capture using these signals:
- `CS` / `XCS`
- `SCLK` / `SCL`
- `MOSI` / `SDI`

This extension assumes:
- **9-bit framing**
- **first serial bit = A0**
- payload byte follows as **D7..D0**

## Decode Rules
For each 9-bit transfer:
1. Read the first bit as `A0`
2. Read the next 8 bits as the payload byte
3. Classify the word:
   - `A0 = 0` → command
   - `A0 = 1` → parameter or display data
4. If the last command was `WRRAM`, `A0 = 1` bytes are displayed as `DATA`

## Example Output
- `CMD 0xAF DISON`
- `CMD 0xAE DISOFF`
- `CMD 0x1D WRRAM`
- `DATA 0x3C (WRRAM data)`
- `PARAM 0xA5 for SWRST`

## Reference Behavior
Relevant protocol behavior for the S1D15103 includes:
- 3-wire 9-bit serial interface support
- command decoding by command decoder
- XCS-controlled active/inactive state
- serial counter reset when inactive
- display RAM writes through `WRRAM`

## Notes
- This extension focuses on **write-side decode**.
- Readback over `SDO` is not decoded.
- If needed, the analyzer can be extended later to reconstruct page/column state and framebuffer contents.
