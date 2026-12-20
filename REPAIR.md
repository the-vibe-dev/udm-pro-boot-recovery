# UDM Pro boot recovery: 113-00723-08 field guide

Use this guide when a **UniFi Dream Machine Pro** stops at “Cannot get status” and its serial boot log reports **`XHCI host controller not found`**. On the unit in this case, the bootloader could not reach the internal eMMC through its USB bridge. Restoring board initialization made the original system readable and bootable again. A later cold boot worked without a laptop attached. Copper WAN port 9 never came back; port 8 carried WAN instead.

**Scope:** One UDM Pro, assembly label **113-00723-08** (reported by the unit as **113-723-8**), Alpine AL324, empty HDD bay. It was recovered from UniFi OS **1.12.22** and later tested on **6.0.19**. Those are case observations, not version recommendations. Do not transfer this workaround to a Pro SE, Pro Max, another board revision, or another boot build based on the screen message.

**Start here:** [Case study](README.md) · [Bench notebook and test ledger](BENCH.md) · [Board dependencies](figures/boot-dependencies.svg) · [Sources](SOURCES.md)

## 1. Protect the network and data first

- Put a working gateway in service if you need the network. Keep this unit isolated until management, DHCP, DNS, and traffic in both directions work.
- If you can still reach the console, download the applicable [UniFi backups](https://help.ui.com/hc/en-us/articles/360008976393-Backups-and-Migration-in-UniFi) before resetting anything. An application backup and a verified image of a storage device serve different purposes.
- Start with [Ubiquiti’s Recovery Mode instructions](https://help.ui.com/hc/en-us/articles/360043360253-UniFi-Recovery-Mode) when the data is protected and the supported path fits your symptoms. The UDM Pro instructions use **LAN port 1** for the computer. An automatic U-Boot TFTP fallback in the serial log is **not** that button-triggered Recovery Mode.
- Do not open or probe a powered chassis. If the case requires internal access, use a qualified repair technician. This project has no verified UART pinout, voltage, or safe powered probing procedure for another board. The linked FCC photos are a visual reference, not a wiring diagram. Do not use a photo to infer wiring.

## 2. Decide whether the failure matches

Record the chassis model, board marking if already safely known, existing OS and bootloader versions if visible, whether the HDD bay is populated, whether supported recovery responds, and the first error in a single untouched cold-boot log. Keep the original capture local. For a known compatible and already safely installed serial interface, the receive-only [capture helper](scripts/capture.ps1) is documented in the [bench notebook](BENCH.md#passive-capture); the original bench capture used 115200 baud, 8N1. It does not send commands or open a U-Boot prompt.

| First solid observation | What it tells you | What to do next |
|---|---|---|
| WAN 9 is down but the OS starts and management works | A failed uplink is not itself a boot fault. | Troubleshoot the uplink or use a supported alternate WAN. Stop here. |
| “Cannot get status,” no usable serial log | The screen does not identify the failed layer. | Follow supported recovery or get a qualified diagnosis; do not infer dead eMMC or missing preload. |
| `XHCI host controller not found` appears before a bad USB device error | The boot stage could not even reach the host needed to read the internal storage. | Compare the exact board/build and boot order below. Do not erase or replace the eMMC based on this alone. |
| The USB host appears but the internal storage does not | A host appearing is not proof that the bridge or eMMC enumerated. | Diagnose the host-to-bridge-to-storage chain; do not apply the initialization case by analogy. |
| The block device appears, but it reports read errors or invalid partitions | The storage is visible; this is a different fault or a second fault. | Preserve what is readable and investigate the media and transport; do not write first. |
| Linux starts but the UI is unreachable | The boot path works far enough to run the kernel. | Check link, unique bench addresses, two-way traffic, then service health. |
| “I2C Preload Disabled!” is the only matching line | That warning also appeared on the successful boot. | It is supporting context, not a diagnosis or a reason to modify the board. |

Compare [the failed capture](evidence/before.txt) with [the instrumented successful capture](evidence/after.txt). The latter shows USB host enumeration, board-ready, vendor image verification, kernel start, and the login prompt in order.

## 3. Establish a baseline without writing

From the repository root, using Python 3.10 or newer:

```sh
python -m unittest discover -s tests -v
python scripts/audit.py --log evidence/before.txt
python scripts/audit.py --log evidence/after.txt
python scripts/compare_plan.py
```

For a local capture, replace `evidence/before.txt` with the path to a private **single-boot** text file. The audit is an offline text comparison. Compare the missing-host flag and the milestone order first. The exact 436-write result is specific to the supplied successful trace; another unit does not have to match it to be healthy. The plan comparison confirms order and values for 662 recorded operations; it does not simulate the hardware, validate a script for a new board, or verify a firmware signature.

On this board, a read at the existing prompt showed preload bits 13:12 equal to `00`. Later EEPROM reads matched the bench backup but did not prove early reads took place during reset. If a qualified technician already has a safe console and wants to compare those observations, see [the read-only bench notes](BENCH.md#read-only-observations-at-an-existing-prompt). **Do not replay EEPROM contents, alter straps, or change clock or power registers to make one number match.** The cause of the latched state was not isolated.

## 4. Reproduce the repair in the same order, not by copying the trace

The following is the sequence that recovered the documented unit. It describes what each stage must establish and where to stop. It is **not** a turnkey flash procedure for a different unit.

| Stage | Action and pass evidence on this unit | Stop if |
|---|---|---|
| 1. Qualify the target | Match assembly, SoC, boot build and boot path to the bench record. Keep a working alternate router and a usable recovery route. Start from an untouched boot and preserve the original state. | The revision, boot build, expected baseline or safe recovery route is uncertain. |
| 2. Try it in RAM first | Restore the missing controller and lane initialization in volatile state using the board-qualified sequence described in [What actually ran](BENCH.md#what-actually-ran). USB enumeration returned, then the original internal disk became readable. No media reformat or bootloader replacement was needed. | A guard mismatches, a command fails, USB does not enumerate, reads fail, or the console resets. Keep the log. Do not rerun a partial sequence over changed state. |
| 3. Prove a normal boot | The board-ready marker was followed by the vendor boot path, successful image verification, the kernel, and a login prompt. The active OS installation matched corresponding vendor payloads in the case checks. | Vendor verification fails, the kernel does not start, or the data does not read back. Use supported recovery or stop for hardware service; never skip image verification. |
| 4. Recover local management | Check LAN 1 with unique bench addresses and actual request/response traffic. The installed system can start without the switch or UI being ready; a link LED alone is not enough. Back up the now-accessible installation before any migration. | There is only one-way traffic, an address conflict, cycling services, or no recoverable backup. |
| 5. Check firmware compatibility separately | The case migration recovered 1.12.22 first and later reached 6.0.19. Review supported updates for the actual device and test each startup before relying on it. The documented workaround excludes an HDD power-control driver with the bay empty; HDD support was not restored or qualified. | The device has a populated bay, the official migration path does not match, or a new build changes an unqualified dependency. |
| 6. Persist only after proving recovery | The original unit used U-Boot’s native environment save, with an SPI backup, after the RAM trial and repeated successful boots. It kept the vendor executable and EEPROM unchanged. Each saved record was read back and checked. See [the case record](README.md#7-remove-the-laptop-from-the-boot-process). | You cannot identify and recover the exact environment layout, lack a verified backup and restoration path, or cannot reproduce a signed boot from a clean start. Keep the repair temporary or stop for service. |

The JSON in this repository is reference data from the successful trial. Its device guard is intentionally redacted; the repo does not include an installer, flash writer, raw environment backup, or an independently tested procedure for restoring another board’s environment. **Do not clear or substitute the guard, paste the trace into a live console, or load a donor’s flash image or environment.** If you need to perform the RAM trial or persistence on a second unit, have the exact board, boot build, device identity and backup/restore path qualified first. A verified backup must cover the original state of that unit, not just the archive’s test files.

## 5. Verify cold boot, network, and remaining limitations

1. Once writes are complete and the device is safe to power down, disconnect the serial adapter and logic analyzer. Remove AC, then restore it. Confirm local management and service readiness without sending any console input.
2. Test LAN management, the supported WAN assignment for **port 8**, DHCP, DNS, and real outbound traffic; record what worked and what did not. The damaged copper WAN port 9 was not repaired. The bench’s two SFP+ cages were tested individually with a 1 Gb/s module, not at 10 Gb/s or simultaneously.
3. Separately record an instrumented cold boot **without serial input**, if a qualified bench setup is already available. Compare milestone order, check for errors, and save the verified backup and raw capture privately. Matching CRCs confirm consistency of the two captured environment records; they do not establish that the other slot will recover a failure.
4. Before relying on unattended operation, qualify clean shutdown, repeated independent cold boots, the intended update path and any standby or failover behavior. The case still showed a shutdown panic, and the attempted downgrade was rejected before installation. A working cold boot does not establish those other capabilities.

### What to share if your result differs

Share the model and assembly, OS and bootloader versions, whether the drive bay is empty, the first relevant serial error, whether the host and block device appeared, and whether the unit did a true cold boot. Redact serial numbers, MAC addresses, exact location, addresses, credentials, environment dumps, and raw support archives.

If you cannot meet the gates above, use vendor recovery or a qualified repair service. The useful result is knowing **which layer failed** without turning a recoverable unit into one that no longer boots at all.
