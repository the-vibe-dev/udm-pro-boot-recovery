# Did lightning kill my UDM Pro?

**Trying to diagnose the same boot failure?** Start with the [UDM Pro boot recovery field guide](REPAIR.md). It separates the matching symptoms from other storage faults and walks through the checks before a temporary repair, persistent change, and cold-boot verification.

**The first time I fixed my UDM Pro, all I had to do was move an Ethernet cable over one port.**

It was August 12, 2022. Thunderstorms were rolling through, and we lost our internet connection. Port 9, the copper WAN port on my UniFi Dream Machine Pro, had gone quiet.

Fortunately, UniFi let me use port 8 as a second WAN. I switched us over, moved the cable, and we were back online. I could live with one dead port.

Then the UDM rebooted.

It wouldn't finish starting. The screen couldn't get its status. I couldn't get anywhere with recovery mode. The warranty was up, so I put it on a shelf.

**It wouldn't boot again for four years.**

Somewhere in those four years I got into IoT hacking. I started getting curious about what devices say over their serial ports before there's a screen or a web interface to tell you what's happening. Eventually I remembered the UDM sitting on that shelf.

I already knew it could run with a dead WAN port. We'd done it. So what was it trying to do at startup that it couldn't do without port 9?

I took it down, opened it up and connected a USB serial adapter. I expected to spend the day chasing an Ethernet problem. The first useful error was about USB.

```text
USB0:   XHCI host controller not found
```

That one line eventually led me back to the original disk, and on that disk were the last few hours of the router's life in 2022.

[Jump to the technical investigation](#1-stop-at-the-first-missing-dependency) · [See the saved boot fix](#7-remove-the-laptop-from-the-boot-process) · [Compare your symptoms](#has-this-happened-to-you)

## What happened in 2022?

The recovered syslog gave me a better timeline than my memory did. On August 12, using the unit's own clock, it had been up about 23¾ days.

| Local time | Last surviving events |
|---|---|
| 12:21:38 | eth8, copper port 9, lost carrier. |
| 12:26:40 | An MDIO read timed out on that port. MDIO is the interface used to manage the Ethernet transceiver. |
| 17:09:58 | UniFi Core requested a reboot. |
| 17:11:02 | Syslog exited. The next available records are from the recovery work. |

I remembered moving the cable. What I hadn't remembered was how long the box kept running. **Four hours, 48 minutes and 20 seconds** passed between port 9 losing its link and UniFi asking for a reboot. Just five minutes after the link dropped, the router was already having trouble talking to the chip behind the jack.

I suspect a surge took out port 9. The logs can't tell me whether lightning was involved, what triggered the reboot, or whether the startup problem was already there, waiting for the next restart.

## Why didn't the second WAN save it?

The setting that got us back online in 2022 lived inside UniFi OS. At startup, a much smaller program called U-Boot had to find the disk and load that OS first. After normal startup failed, the serial trace showed U-Boot trying a TFTP fallback while a PHY was unresponsive. That’s distinct from Ubiquiti’s documented button-triggered [Recovery Mode](https://help.ui.com/hc/en-us/articles/360043360253-UniFi-Recovery-Mode), which tells UDM Pro owners to use LAN 1.

| Path | Where it failed | What changed the outcome |
|---|---|---|
| Normal boot | U-Boot couldn't see the USB host controller, so it couldn't reach internal storage. | Rebuilding controller and lane setup made the original disk visible. |
| Observed TFTP fallback | The serial trace showed a network fallback and an unresponsive PHY. | Bringing up the internal switch gave me another way into the running system. |
| Everyday internet access | Copper WAN 9 still had no physical link. | I used port 8 as WAN again once the OS started. |

I still wish the front panel had told me which controller was missing. Moving the cable in 2022 changed the running system’s uplink. It did not change what the bootloader needed to start.

[Boot dependency diagram](figures/boot-dependencies.svg) · [Offline checks](#run-the-offline-checks) · [Technical record and tests](BENCH.md) · [Sources](SOURCES.md)

> **Scope** — One UDM Pro, assembly label 113-00723-08, reported as 113-723-8. Empty drive bay. This is a case study, not a general unbrick procedure. The public trace contains real, board-specific register operations. Never paste those into a console. No installer or flash writer is included.

![The missing USB host blocked access to internal storage before UniFi OS could use port 8. Restored startup reached the same OS and port 8 still served as WAN.](figures/boot-dependencies.svg)

## 1. Stop at the first missing dependency

I recorded the UART at **115200 baud, 8N1**, then interrupted U-Boot. Here are selected lines from repeated attempts, grouped by symptom.

```text
I2C Preload Disabled!
EEPROM Revision ID = 00
USB0:   XHCI host controller not found
** Bad device usb 0 **
Recovery boot failed! Trying TFTP network boot...
```

The front display was downstream of several failures. U-Boot itself could execute, yet it couldn't find the xHCI host controller. On this board the internal eMMC sits behind a GL3224E USB bridge. If the host controller never appears, the bootloader has no way to ask the storage device for a single sector. Network recovery also ran into a PHY that wouldn't answer.

That changed the first experiment. I left the flash contents alone and asked whether I could restore the path to the disk in RAM.

## 2. Separate EEPROM access from early preload

At the U-Boot prompt, the PBS bootstrap word at `0xFD8A8110` repeatedly read `0x0FFFCEF5`. The [Alpine V2 parser](SOURCES.md) decodes bits 13 and 12 as `00`, selecting **no preload**. This matches the warning exactly. It says what the chip sampled, without telling us why.

I saved an EEPROM read at 7-bit address `0x57`. A 2 MHz logic capture showed 20 successful reads, all at offsets of `0x0400` or above. The first was about 326 ms into the recording. All **1,160 returned bytes** matched the backup. That's evidence for later bus access. It doesn't prove that the processor read the early startup records at reset.

The backup contained 16 apparent initialization records. One held `FF39A324` for the device ID word at `FBFF4100`. The live value there was zero. Several other values differed too. I treated these as clues. Some records deal with clocks and divider sequencing, and a running processor is a poor place to replay them blindly. [Record layout and interpretation](BENCH.md#what-was-in-the-eeprom).

## 3. Recover the controller before repairing the disk

The breakthrough was rebuilding enough of the missing board setup in volatile state. I compared the PCI functions that responded with the ones that were absent, restored controller configuration, initialized the high-speed serial lanes (SerDes), checked lock and let U-Boot enumerate USB again.

```text
USB XHCI 1.00
scanning bus 0 for devices... 3 USB Device(s) found
```

Now U-Boot could read the original system. The installed Linux kernel started. That was a much stronger test of the storage hypothesis than repeatedly trying the recovery button. It also exposed the next problem. The OS could start without a usable management path, and the management service was cycling.

## 4. Get the switch and management traffic back

I tried the single copper WAN jack, the two SFP cages and the internal switch separately. A module answering on I²C, a link LED, and a successful round trip are three different tests. At one stage the PC could see frames from the UDM and couldn't get a reply.

Restoring the missing Ethernet function, board configuration and Realtek switch initialization brought back `switch0`. With controller loopback off I got two small IPv6 replies and **10/10** at 1,400 bytes on LAN 1. The recovery screen and link lights returned. On the installed OS, the short watchdog cycle stopped. A separate duplicate IPv4 address on the bench PC initially masked that progress. Moving the PC to a free address restored local management.

Once the console was available, I enabled SSH through the UI and collected the evidence before migrating. I moved the recovered LAN to a separate subnet and put port 8 back to work as a DHCP WAN for the bench test. The upstream was my working router. Keeping those networks distinct made testing much easier.

## 5. Check the original installation

I captured a support archive, Network backups, SPI flash readbacks, boot samples and a full live image of the internal disk. The image contained **30,777,344 sectors, or 15,758,000,128 bytes**. The receive-stream SHA-256 matched a local reread. Both GPT headers and partition arrays passed their CRC checks. The active kernel, root filesystem payload, U-Boot payload and recovery image matched the corresponding 1.12.22 UDM Pro distribution.

That substantially weakens the case for a corrupted active image. It doesn't measure NAND endurance or certify every future write. Two partitions were live during imaging, so the copy has no database snapshot guarantee. The memory capture was partial. Private images, environment dumps, user settings and raw logs stay off GitHub.

## 6. Bring the OS forward, then finish the ports

The route this unit took was **1.12.22 → 1.12.38 → 2.4.27 → 2.5.17 → 3.0.20 → 3.1.16 → 5.1.35 → 6.0.19**. This is the history of one migration. Use the vendor's current offers for your device. I monitored UART through the reboots and adapted the assisted startup as the kernel and boot layout changed. The 2.4.27 storage migration completed.

On 5.1.35 I saw a panic in the HDD power-control driver with an empty bay. The eventual startup excludes `ui_hdd_pwrctl`. **The drive bay stays empty.** SATA, drive cooling and recording are outside the recovered configuration.

On 6.0.19, initializing SerDes D and C before the Linux handoff changed the SFP result from lights without useful traffic to reproducible replies. Both cages passed individually with the same 1G copper module. I didn't test 10G or both at once.

Port 9 never returned a PHY ID. Reset requests and slower management clocks didn't change that. A fixed-link setting could make Linux report 1 Gbps while the peer had no carrier and received no data. I stopped physical probing when the meter readings became inconsistent. There is no confirmed short, failed chip or identified bootstrap resistor. Port 8 remains the practical WAN workaround.

## 7. Remove the laptop from the boot process

The first successful sequence needed an operator on UART. The full script was too large for the saved environment. I encoded repetitive operations as short tokens and used the existing U-Boot shell to expand them. A dry run and a RAM trial let me compare the expanded operations before saving anything.

The saved command on this device is `run boardtrial && run multiboot`. The first part checks device identity and starting conditions, restores the controllers and prints `BOARD_READY`. The second uses the vendor's boot selection and FIT checks. The U-Boot executable and EEPROM were unchanged. **The persistent change is in the two U-Boot environment slots in SPI flash.**

I saved one copy using the native environment mechanism, verified automatic boot and read it back, then populated the second from a fresh interrupted start. Both records had valid CRCs, flags 1 and 0, and identical payloads. I did not deliberately corrupt a slot to test failover.

The decisive test was disconnecting UART and the analyzer, removing AC and bringing the box up on its own. The services and network came back. A separate recorded cold boot with only UART attached repeated all 436 SerDes writes, passed the image checks and reached Linux with no serial input.

## Run the offline checks

From the repository root with Python 3.10+ and no additional packages:

```sh
python -m unittest discover -s tests -v
python scripts/audit.py --bootstrap 0x0fffcef5
python scripts/audit.py --log evidence/before.txt
python scripts/audit.py --log evidence/after.txt
```

The failure sample reports a missing xHCI controller. The successful sample still reports disabled preload, then 436 matching writes and the boot markers in order. These are filtered excerpts. The analyzer compares this case's text patterns and cannot independently authenticate firmware or establish service health.

For a **private local** pair of already acquired 64 KiB environment partitions from this layout:

```sh
python scripts/audit.py --slots private/mtd1.bin private/mtd2.bin
```

The script prints flags, sizes and CRC results without printing environment values. [Bench notes](BENCH.md) cover passive capture, interpretation, failure cases and upgrade planning.

## Four years later, back on port 8

The part I keep coming back to is that the successful boot still prints **`I2C Preload Disabled!`**. Port 9 still doesn't link, either. This time the saved startup sequence brings up the controllers anyway, and the router gets far enough to use port 8 again.

I changed several initialization settings together. I can show that this board boots with an unresponsive WAN transceiver. I can't show that losing that transceiver caused the missing controller setup in the first place.

| December 2026 bench result | What I verified |
|---|---|
| Cold boot | AC removed, UART and analyzer disconnected. Came back on its own. Separate instrumented boot captured below. |
| Installed OS | Original 1.12.22 recovered, then migrated to UniFi OS **6.0.19**. Signed vendor boot path retained. |
| Network | LAN 1 management and WAN 8 working. SFP+ ports 10 and 11 each passed two-way tests at 1 Gbps. |
| Still open | Copper WAN 9, physical cause of the reset state, HDD support, shutdown panic and behavior across a future upgrade. |

## Would I use this as a standby gateway?

Only after more testing. A checked rollback to 6.0.17 was rejected before installation. It left 6.0.19 running. The two packages contained identical U-Boot code, but no upgrade has exercised the saved recovery yet. I also still see a kernel panic after filesystem sync and the final power-down message. Shadow Mode and reliable unattended failover remain unverified.

## Has this happened to you?

I'm especially interested in cases where **only one half of this story** happened.

- Did copper port 9 die after a storm while the UDM Pro kept booting normally? Did it survive the next cold start?
- Did you get “Cannot get status” and a missing xHCI controller while port 9 still worked, or with no storm nearby?
- If you already have a healthy 113-00723-08 capture, what were bootstrap bits 13:12? Did you see an early EEPROM read before the later traffic at 0x57?

If you reply, include the board revision if known, OS version, what was connected to WAN, and what happened before and after the first restart. Reports without storms are just as useful. Please leave out exact locations, serial numbers, MAC addresses, credentials and raw support files.

*Independent repair notes. The diagram is conceptual, not a wiring schematic. The [FCC photo exhibit](https://fccid.io/SWX-UDMPRO/Internal-Photos/Internal-Photos-4365483) is linked for component context; the photos are not redistributed here.*
