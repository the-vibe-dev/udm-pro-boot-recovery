# Bench notebook | UDM Pro 113-00723-08

[Case study](README.md) · [Repair field guide](REPAIR.md) · [Boot dependency diagram](figures/boot-dependencies.svg) · [Reference links](SOURCES.md)

## If your screen reports the same symptom

The display alone is too vague to identify this failure. A usable controller with storage I/O errors belongs in a different investigation. Start with the vendor recovery guidance and keep a copy of the data before considering any reset.

| First observation | Next question |
|---|---|
| No console output | Is the serial interface already known to work with this board? A silent log alone doesn't establish a dead SoC. |
| Preload disabled, but USB and Linux start | What happened later? This warning survives our successful boot too. |
| Missing xHCI and bad USB device | Is the host function present before examining media or partition contents? |
| Host appears but no disk | Does the bridge enumerate? Does the block device appear? Keep the three layers separate. |
| Disk visible and reads fail | Preserve what is readable. Investigate media, power and transport before any write. |
| Linux runs but the UI is unreachable | Check link, packet counters in both directions, correct interface, address conflicts and service status. |

### Passive capture

The case used a USB serial interface, an eight-channel 24 MHz analyzer sampled at 2 MHz for the EEPROM, a meter, an isolated second USB Ethernet adapter and a Dell FCLF8521P2BTL-DL copper SFP. The analyzer's advertised maximum isn't the sample rate of the trace.

For a known, correctly installed UART interface, the public PowerShell script records received bytes only. It doesn't query the unit, interrupt startup or send commands. Use the actual COM port, one reader at a time. The following uses COM17 as the bench example.

```powershell
[System.IO.Ports.SerialPort]::GetPortNames()
./scripts/capture.ps1 -Port COM17 -Seconds 300
```

Keep raw output private. The dependency diagram and linked photo exhibit are not wiring diagrams. This is mains-powered equipment. No live probing, capacitor discharge, strap modifications, PSU access or soldering are required for the offline analysis. Leave internal work to qualified personnel.

### Read-only observations at an existing prompt

These are individual observations from the Alpine U-Boot build used here. If the build, SoC or memory map differs, stop at the passive log. A memory-mapped register read is only meaningful at a confirmed address. Never paste prompts or the JSON trace.

```text
dev_info
md.l fd8a8110 1
```

For this V2 field only, `(word >> 12) & 3` produced 0. Values 1 and 3 select I²C and 2 selects SPI slave. Bit 23 selected 0x57. The observed setting is a latched state. The physical package ball and board resistor responsible for bit 12 have not been identified.

## What was in the EEPROM

The separate I²C part at 0x57 and the SPI partition labeled EEPROM are different evidence sources. The I²C read contained repeated 12-byte markers at 0x0000 and 0x00D8, an unclassified header at 0x000C, then 16 apparent little-endian triples from 0x0018. Each looked like data, destination, and zero. The role of the third word is unknown.

| Offset | Destination | Stored | Live at prompt | Interpretation |
|---|---|---|---|---|
| 0x0018 | FD8B400C | 00000007 | 00000007 | Control output enables |
| 0x0024 | FD8A8118 | 1C000000 | 00000000 | Read QoS |
| 0x0048 | FD860C04 | 1D4CC00D | 1D4CC00F | Northbridge PLL |
| 0x0060 and 0x006C | FD860C20 | 000C5003 then 000C7003 | 00040001 | Two steps at one address |
| 0x0078 | FBFF4100 | FF39A324 | 00000000 | Device and revision word |
| 0x00B4–0x00CC | FBFF4114–FBFF411C | v2sil-39-rc1 | All zero | Three text words |

This is a structural interpretation of a private copy. U-Boot sees a later moment than power-on. The common destination and PLL operations are good reasons to avoid treating this table as a flat register restore. The fix initializes downstream controllers with the processor already running.

## What actually ran

The relevant build was UniFi OS 6.0.19 (7ffc2e2) with Alpine U-Boot 2015.07-alpine_db-2.21-HAL. The board-specific reference is deliberately stored as data. It has an invalid device guard. Do not substitute another identity or strip the guard.

* [Trial operations](evidence/trial.json) are the expanded design from the successful assisted boot. It includes eight initial checks, register comparisons, other control actions and a final handoff.
* [Compact definitions](evidence/compact.json) preserve the original serial-entry quoting inside JSON. They are a reference for studying the compression, not a binary environment or script to load. The live device identity in each file has been replaced by `DEVICE_ID_REMOVED`.
* [Before](evidence/before.txt) contains selected failure lines across retries. [After](evidence/after.txt) contains distinct milestones and all 436 SerDes lines from an instrumented automatic boot. Repeated messages and unrelated lines were removed. The separate cable-free boot could only be verified from the network afterwards.

### Execution order

1. Check the target identity, model, FIT index, system ID, boot carrier, kernel name, payload address and empty extra boot arguments. Confirm expected starting values, including the bootstrap word and controller state. The checks don't identify every possible firmware incompatibility.
2. Load the device tree, establish the board state and restore missing PCI functions. Compare expected transitions before continuing. A scratch word in the future kernel buffer supported comparisons before the kernel load.
3. Apply SerDes profiles in the observed order A, B, D, C. The trace contains 126, 104, 112 and 94 writes respectively. A includes external PCIe initialization. Confirm lock and check USB device selection. D and C use the 156.25 MHz profiles for the SFP paths.
4. Complete the board handoff, PHY control and Realtek programming. Twelve indirect transactions expand to 48 MII writes. Keep the failing copper PHY out of the working uplink path.
5. Apply the empty-bay HDD driver exclusion, load boot arguments and emit `BOARD_READY`. Only after that success does the saved command run vendor multiboot. A mismatched guard or partial initialization calls for inspection, never a second run over live state.

The compact design fits 58 custom variables into 8,641 bytes before vendor variables and the two startup settings. The recorded environment contains 144 variables. Each 64 KiB slot holds a 16,384-byte record at offset zero. Four bytes of little-endian CRC32 cover bytes 5–16,383. Byte 4 is a separate flag. Each data area used 15,093 of 16,379 bytes, leaving 1,286 bytes. The flag isn't protected by that CRC.

The native save operation was performed only after dry expansion, live RAM trials, signed kernel startup, service checks and a private SPI backup. We used a fresh interrupted boot for each save. Saving transient post-start variables risks making the next boot fail. A second verified copy protects against some single-slot damage. It cannot protect against both slots being replaced or a changed bootloader interpreting them differently.

### Reproduce the comparisons locally

```sh
python scripts/compare_plan.py
python scripts/audit.py --log evidence/after.txt
python -m unittest discover -s tests -v
```

The first script checks 178 memory operations including comparisons, 436 SerDes writes and 48 MII writes in order, totaling **662**. It deliberately ignores delays, shell quoting, GPIO timing and high-level commands. It doesn't emulate U-Boot. The second checks the UART-reported SerDes sequence and milestone order. Supply one boot at a time. A text match cannot verify power quality, PHY waveforms, actual register readback or the authenticity of the selected image.

## Test ledger

| Experiment | Observed | Limit |
|---|---|---|
| Logic capture | 20 reads at 0x57, 1,160 matching bytes | No proof of initial 0x0000 read or EEPROM integrity outside those bytes |
| Live storage | Full 15,758,000,128-byte transfer, stream/reread match, both GPTs valid | No direct lifetime metric or full write test |
| LAN 1 | 2 small replies and 10/10 larger IPv6 replies | Direct bench path |
| WAN 8 | DHCP, default route, DNS, HTTPS console, post-start 20/20 replies each to gateway and two public targets | Initial startup samples lost packets |
| WAN 9 / eth8 | No peer carrier at auto, 100 or 10 Mbps. Address 4 failed ID reads, sweep found no direct ID | No physical fault isolated |
| Port 10 / eth9 | D lane 2, bus 2. 6/6 large IPv6 replies, then 12/12 after warm restart. No counter errors or drops on repeat | Temporary isolated enable, 1G module |
| Port 11 / eth10 | C lane 2, bus 3. 5 small and 22 large replies, HTTPS 200 | Earlier FIFO parity indication warrants monitoring |
| System | UniFi Network, Core and ubios-udapi-server active. Network restart counter zero in final check | No production soak or Shadow Mode test |
| Saved boot | Hands-off warm boots and separate cold boot without adapters | Failover between intentionally damaged slots untested |
| Controlled rollback | 6.0.19 to 6.0.17 rejected, exit 8. No pending image. Both environment copies identical to pre-attempt | No firmware round trip occurred |
| Shutdown | File systems synced, power-down message, then kernel panic exiting init | Clean hardware power-off unresolved |

### Remaining hardware questions

U51 is the Atheros AR8033 associated with port 9. The switch returned an indirect ID of `001c:c982` on either side of the PHY tests. The management controller can reach at least one target. That result can't establish continuity or valid electrical signaling at U51. A separate early switch timeout at address 17 followed by successful registration is distinct from repeated failure at address 4.

GPIO 3 changed state in software. Slower MDIO timings didn't recover a PHY ID. The apparent high clock channel on the analyzer didn't establish whether a usable clock reached the PHY during a transaction. Meter readings conflicted. No component replacement is justified by those observations alone.

The next useful comparison would pair a known-good matching board with the same cold-start timing, reset state, local supply sequencing, reference clock and simultaneous MDC/MDIO capture. A schematic or confirmed continuity map would be needed before assigning any physical preload strap. The FCC exhibit cannot supply that information.

## Future update plan

1. Keep a verified application backup, private SPI readbacks, current disk image, recovery notes and working serial access. Retain a functioning primary router. Keep the HDD bay empty.
2. Use the model-specific official offer and review migration requirements. Compare the bootloader, environment layout, kernel, device tree, board selection, boot variables and driver changes against the working build. Identical bootloader bytes alone aren't a compatibility test.
3. Schedule downtime. Observe all reboots with passive UART. Never remove power during a write. On unexpected guards, signature failures or repeated resets, preserve the log and stop. Use the vendor's supported recovery process or qualified assistance.
4. Verify signed boot messages, both environment records, application state, DHCP, DNS, bidirectional traffic and the empty-bay workaround. Confirm a separate cold boot before considering unattended use.

Automatic OS updates were paused on the bench for controlled testing. This is not a recommendation to leave a gateway indefinitely unpatched.
