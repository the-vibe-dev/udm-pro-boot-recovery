# Sources and reuse notes

## Visual reference

[Ubiquiti Inc., SWX-UDMPRO, Internal Photos, exhibit 4365483](https://fccid.io/SWX-UDMPRO/Internal-Photos/Internal-Photos-4365483), report by CEPASS Technology Corp. Page 14 has board and storage views; page 16 shows the copper WAN area. The certification sample may differ from the repaired unit. Public access does not establish redistribution rights, so this repository links to the exhibit instead of bundling the photos or annotated atlas.

The [boot dependency diagram](figures/boot-dependencies.svg) is an original conceptual illustration of the observations in this case. It is not a schematic.

## Technical references

The Alpine HAL describes the silicon. Exact board connections need independent evidence.

- [Bootstrap field map](https://github.com/delroth/alpine_hal/blob/eb6b9f132c08eb3cd70a6a94586bcd689a244d0a/drivers/pbs/al_hal_bootstrap_map.h) and [Alpine V2 parser](https://github.com/delroth/alpine_hal/blob/eb6b9f132c08eb3cd70a6a94586bcd689a244d0a/drivers/pbs/al_hal_bootstrap.c#L385-L430).
- [EEPROM address selection](https://github.com/delroth/alpine_hal/blob/eb6b9f132c08eb3cd70a6a94586bcd689a244d0a/drivers/pbs/al_hal_bootstrap.c#L624-L652), [register map](https://github.com/delroth/alpine_hal/blob/eb6b9f132c08eb3cd70a6a94586bcd689a244d0a/reg_xref_alpine_v2.txt) and [PLL controls](https://github.com/delroth/alpine_hal/blob/eb6b9f132c08eb3cd70a6a94586bcd689a244d0a/drivers/ring/al_hal_pll_regs.h).
- [SerDes initialization](https://github.com/delroth/alpine_hal/blob/eb6b9f132c08eb3cd70a6a94586bcd689a244d0a/drivers/serdes/al_hal_serdes_hssp_init.c).
- [UniFi Recovery Mode](https://help.ui.com/hc/en-us/articles/360043360253-UniFi-Recovery-Mode) and [advanced updating guidance](https://help.ui.com/hc/en-us/articles/204910064-UniFi-Advanced-Updating-Techniques). The board workaround is unsupported.
- Official releases for [6.0.17](https://community.ui.com/releases/UniFi-OS-Dream-Machines-6-0-17/87d1677b-ef07-474a-9e65-bf55016560ec) and [6.0.19](https://community.ui.com/releases/UniFi-OS-Dream-Machines-6-0-19/947e3cbf-473b-4126-9e1e-7b47e913453a).
- [Community eMMC discussion](https://www.reddit.com/r/Ubiquiti/comments/1x0r3fg/udm_pro_emmc_repair/) for context.

The first-person account draws on the owner's bench logs, old syslog, captures, image verification and local flash readbacks. Private images, full environment dumps, support archives, user settings and raw logs are excluded. The tests reproduce data comparisons, not the hardware experiment.

The storm and the switch to port 8 as a second WAN are from the owner's account. The event times come from the device clock. The surviving logs don't timestamp the cable move or establish a lightning strike, surge or cause of the first failed boot.
