# V1 power, protection, and carrier interfaces

Research date: 2026-11-30. Origin: delegated engineering research for the current ESP32-primary V1 discussion, checked against manufacturer documentation. Read with [engineering handoff](../engineering-handoff.md), [architecture](../architecture.md), and [hardware inventory](../hardware.md). This is preliminary engineering research, not a certified design or purchase-ready schematic. The owner has authorized the V1 ESP32-primary/Wi-Fi/switched-Pi direction. Specific components and pin mappings remain proposals; earlier suggestions are historical research.

## Recommended partition

**Proposal/inference:** make the ESP32-S3 the always-powered supervisor and sole source of steering/ESC commands. It owns GNSS acquisition, local control deadlines, battery policy, telemetry/Wi-Fi, and Pi lifecycle. The Pi Zero 2 W or Pi 4 is an optional, switched perception/logging computer that supplies timestamped observations or bounded requests, never raw actuator authority. Neither internet access nor a running Pi should be necessary to stop the crawler.

An ESP32-S3 module provides 2.4 GHz Wi-Fi, UARTs, LED PWM, and motor-control PWM peripherals. A WROOM module avoids designing the chip's RF matching network from scratch; module selection still determines available pins, antenna provisions, and flash/PSRAM constraints. [Espressif chip datasheet, peripheral list](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf), [WROOM-1/1U datasheet](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf).

**Proposed power tree:**

```text
assumed 2S pack (6.0–8.4 V operating envelope; not selected)
  -> pack-adjacent main fuse + service disconnect + polarity protection
  -> protected battery distribution / battery current shunt
       |-> logic branch fuse -> 3V3_AON buck -> ESP32 + watchdog + GNSS
       |-> compute branch fuse -> 5V1 buck -> controlled eFuse -> 5V_PI
       |-> drive branch fuse -> physical latching stop / rated cutoff -> ESC
       `-> separately sized servo supply -> steering servo
```

**Proposal:** keep drive, servo, always-on logic, and compute supplies separately routed and decoupled. Here “separate” means independent rails and load-current return paths with a planned common reference; galvanic isolation is not established. Motor/servo currents must return directly to power distribution, not through controller ground traces or a logic ribbon. Do not parallel an ESC's BEC output with another regulator. Servo voltage and current, ESC battery tolerance, connector ratings, fuse values, transient suppression, and battery chemistry/protection remain unknown until exact parts and stall measurements exist.

The 6.0 V lower bound is a converter-design assumption, **not** an approved pack-discharge threshold. Battery/BMS limits, cell imbalance, cold operation, wiring sag, charging, and solar input require separate selection. Preserve enough energy to stop and request Pi shutdown before the pack's protection trips; sudden pack loss cannot guarantee clean shutdown without a sized hold-up supply.

## Evidence and component candidates

These are IC candidates for a later PCB, not complete regulator modules. Inductors, capacitors, compensation/layout requirements, thermal copper, protection tolerances, and enclosure testing remain necessary. DigiKey links identify parts only; availability and prices are not being asserted.

| Function | Primary-source facts | Proposed use and limits | Distributor reference |
| --- | --- | --- | --- |
| Logic buck | [TI TPS54302](https://www.ti.com/product/TPS54302): 4.5–28 V input, 3 A synchronous buck | Separate 3.3 V logic regulator; capacity is not expected logic consumption. Budget ESP32 radio bursts plus peripherals. | [TPS54302DDCR](https://www.digikey.com/en/products/detail/texas-instruments/TPS54302DDCR/6572466) |
| Compute buck | [TI TPS56637 datasheet](https://www.ti.com/lit/ds/symlink/tps56637.pdf): 4.5–28 V input, 6 A output capability, power-good output | Candidate 5.1 V supply for either Pi; inspect dropout, efficiency, transient response, and thermal limits at 6.0 V input. Chip current rating is not a completed-board guarantee. | [TPS56637RPAR](https://www.digikey.com/en/products/detail/texas-instruments/TPS56637RPAR/10715537) |
| Basic Pi load switch alternative | [TI TPS22990](https://www.ti.com/product/TPS22990): 0.6–5.5 V input, 10 A rating, controlled rise time, PG, optional output discharge; no overcurrent response | Use only after the 5 V regulator, never directly on 8.4 V. Add separate current limiting and reverse-path protection. Its 10 A rating does not protect Pi wiring. | [TPS22990DMLR](https://www.digikey.com/en/products/detail/texas-instruments/TPS22990DMLR/6148959) |
| Preferred protected Pi switch family | [TI TPS25947 datasheet](https://www.ti.com/lit/ds/symlink/tps25947.pdf): 2.7–23 V, back-to-back FET reverse blocking, adjustable inrush/current threshold, variants with fault/PG and differing fault behavior | Place on regulated compute rail; choose exact suffix deliberately, including latch/retry behavior. The linked 470A is a candidate, not a substitute for reviewing the comparison table. Its FLT signal must not be labeled PG. Provide a separate voltage monitor if PG is unavailable. | [TPS259470ARPWR](https://www.digikey.com/en/products/detail/texas-instruments/TPS259470ARPWR/14123984) |
| Independent watchdog | [TI TPS3431](https://www.ti.com/product/TPS3431): 1.8–6.5 V supply, programmable timeout, active-low open-drain output | Run from 3V3_AON. Timeout must independently clear a latched actuator permit; optionally also assert ESP32 reset. A software watchdog alone does not provide this path. | [TPS3431SDRBR](https://www.digikey.com/en/products/detail/texas-instruments/TPS3431SDRBR/9597847) |
| Power measurement | [TI INA226](https://www.ti.com/product/INA226): 36 V, 16-bit I2C current/voltage/power monitor with alert | Measure total pack and/or compute current using separate, sized Kelvin shunts. Sense leads can reach the logic PCB; drive current cannot. Telemetry is not a replacement for fuse/cutoff protection. | [INA226AIDGSR](https://www.digikey.com/en/products/detail/texas-instruments/INA226AIDGSR/2687236) |
| Off-domain signal buffer | [TI SN74LVC2G125](https://www.ti.com/product/SN74LVC2G125): three-state buffers, Ioff partial-power-down/back-drive protection | Candidate for UART isolation, powered from the receiving domain with OE held disabled during sequencing. Check every signal direction and unpowered condition; this is electrical buffering, not galvanic isolation. | Manufacturer source is sufficient at this stage. |

Raspberry Pi recommends **5 V / 2.5 A for Zero models** and **5 V / 3 A for Pi 4B**. Those are supply-capacity recommendations, not measured idle or mission power. [Official power-supply table](https://www.raspberrypi.com/documentation/computers/getting-started.html#power-supply). For illustration only, 5.1 V × 3 A = 15.3 W, which would require about 2.83 A at 6 V with an assumed 90% conversion efficiency. Neither that load nor that efficiency has been measured here. Camera, USB devices, boot peaks, cable drop, radio activity, and temperature must be included in measurements before battery/solar sizing.

## ESP32 power and boot constraints

Espressif recommends a 3.3 V supply with at least 500 mA capability; relevant supply domains operate at 3.0–3.6 V. CHIP_PU enables the chip high and resets it low, and must rise after power stabilizes. Follow the reference decoupling/reset network and provide a supervisor if the rail ramp/brownout behavior warrants it. [Espressif schematic checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html).

GPIO0, GPIO3, GPIO45, and GPIO46 are strapping pins. Reserve them from vehicle control connections; external loads must not change boot straps. Reserve GPIO19/20 for USB, GPIO43/44 for UART0 service, and memory-occupied pins according to the exact module SKU. Some octal-memory configurations occupy GPIO33–37. GPIO is not a battery-voltage or 5 V input: respect the datasheet's supply-relative input limits. [Chip datasheet, boot and electrical chapters](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf), [module pin restrictions](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf), [hardware checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html).

**Proposal:** provide physical pull-downs on actuator-permit/gate-control nets and a disabled-by-default PWM buffer. Reset, bootloader entry, unplugging the ESP32, and watchdog failure must remove the permit independently of firmware pin initialization. Require manual rearm after kill/watchdog faults; restoring power or Wi-Fi must not resume motion automatically. Do not assume a low PWM signal means neutral for an unselected ESC. Verify the ESC's missing-pulse behavior, arming sequence, braking, reverse transition, and safe steering behavior with wheels lifted first. Motor cutoff can remove electrical braking; slope rollback requires mechanical/braking evaluation.

## Pi lifecycle and off-state isolation

Three actions have different meanings:

| Action | Proposed implementation | What it establishes |
| --- | --- | --- |
| Firmware/application restart | Restart a Pi service or request an OS reboot over the supervisory protocol | Software recovery; it does not prove that the 5 V rail or attached devices reset. |
| Pi hard power cycle | ESP32 disables Pi interface drivers, removes switched 5 V, verifies the rail has discharged, then reapplies power | Electrical restart; forced removal while the OS is live is an unclean recovery action. |
| Emergency motor kill | Physical latching device interrupts a properly rated drive-energy path and clears actuator permission independently of both CPUs | Motor-energy removal; it is not Pi shutdown, Wi-Fi stop, or a software reset. |

Official `gpio-shutdown` can turn an input event into an OS shutdown request. Official `gpio-poweroff` indicates when external power can be removed, starts inactive, and produces an active/inactive/active sequence. It **changes normal halt/reboot behavior**, disables GPIO3 wake, and explicitly requires external power switching. [Raspberry Pi overlay reference, gpio-shutdown and gpio-poweroff](https://raw.githubusercontent.com/raspberrypi/firmware/master/boot/overlays/README). Consequently, a proposed configuration is `gpio-shutdown` on BCM17 plus active-high `gpio-poweroff` on BCM26, with ESP32 latching the first valid completion event and removing power. Treat restart with this configuration as a coordinated off/on cycle; validate actual OS/kernel behavior rather than promising ordinary reboot semantics.

**Proposed state machine:** OFF → enable regulator/switch → verify 5V_PI → BOOTING → require application-ready message plus live heartbeat → RUNNING → shutdown request → wait for poweroff-complete → isolate signals → switch off → verify discharge → OFF. Separate application heartbeat from shutdown completion: an absent heartbeat is not permission to assume storage is safe. A poweroff event is accepted only in an armed lifecycle state; ignore startup noise. Bound boot/shutdown time and retry count, log forced cuts, and latch persistent failures with the drive inhibited. Exact timeouts require bench measurements.

**Proposal:** keep Pi power control separate from the actuator reset path. Use an always-on, power-on-cleared latch so an ESP32 reset can inhibit drive immediately while retaining Pi power long enough to recover and request shutdown. Clear the Pi latch only by an explicit off command or defined battery/protection action. Latch inputs require pull-downs. A simpler direct GPIO-to-switch enable will cut Pi power whenever ESP32 resets; document that unclean-shutdown tradeoff if chosen instead. No latch design has been implemented or validated.

Pi UARTs are 3.3 V; the default primary UART assignment differs between models and wireless configurations. Configure the selected port explicitly and remove the serial login console from the supervisor link. [Official UART documentation](https://www.raspberrypi.com/documentation/computers/configuration.html#configure-uarts). Pi GPIOs are not 5 V tolerant. [Official GPIO documentation](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio).

**Electrical inference:** a switched 5 V wire alone does not establish that the Pi is electrically off. UART, GPIO pulls, USB VBUS, powered peripherals, or development cables may provide unwanted current paths. Isolate all ESP32→Pi signals while the Pi is unpowered, use only Pi-domain pulls on Pi-side inputs, and protect the reverse direction when ESP32 is unpowered. An open-drain shutdown driver with a Pi-domain pull-up is one candidate; UART/heartbeat/off-complete paths need separately reviewed buffering. Verify Pi 5 V and 3.3 V collapse with all external cables attached. A reverse-blocking eFuse prevents its own output-to-input path; it cannot block unrelated GPIO or USB paths. [Buffer Ioff specification](https://www.ti.com/product/SN74LVC2G125), [eFuse topology](https://www.ti.com/lit/ds/symlink/tps25947.pdf).

## Proposed carrier pin contract

This is a concrete **draft logical allocation**, not a fabricated connector pinout. ESP numbers are GPIO numbers, not WROOM pad numbers. Confirm the exact module/development-board schematic before routing. Direction is relative to ESP32. All logic is 3.3 V unless explicitly stated. `J_CTRL` is a proposed keyed 24-position low-current controller-to-power/interface connector. The carrier performs buffering and rail switching. Its spare positions are intentional; do not put motor current through this connector.

| J_CTRL | Net | ESP32 GPIO | Direction / proposed behavior |
| --- | --- | --- | --- |
| 1 | 3V3_AON | supply | Logic supply only; budget connector/trace rating separately |
| 2 | GND_LOGIC | ground | Logic reference |
| 3 | GNSS_TX_TO_ESP | 4 | Input, UART1 RX |
| 4 | ESP_TX_TO_GNSS | 5 | Output, UART1 TX |
| 5 | GNSS_PPS | 6 | Optional input; not a heading measurement |
| 6 | ESC_PWM_RAW | 7 | Output through disabled-by-default carrier buffer |
| 7 | STEER_PWM_RAW | 8 | Output through carrier buffer; servo power elsewhere |
| 8 | ACTUATOR_PERMIT_REQ | 9 | Output, external pull-down; cannot override kill/watchdog latch |
| 9 | PI_PWR_ON_REQ | 10 | Output pulse to AON power latch; pull-down |
| 10 | PI_SHUTDOWN_REQ_N | 11 | Output through open-drain/interface driver to Pi BCM17, physical 11 |
| 11 | PI_OFF_COMPLETE | 12 | Input from Pi BCM26, physical 37, through off-safe interface |
| 12 | PI_APP_HEARTBEAT | 13 | Input from proposed Pi BCM27, physical 13, through buffer |
| 13 | PI_5V_GOOD | 14 | Input from independent rail monitor or selected switch PG, 3.3 V pull-up |
| 14 | ESP_TX_TO_PI | 15 | UART2 TX to Pi BCM15/RXD, physical 10, through off-safe buffer |
| 15 | PI_TX_TO_ESP | 16 | UART2 RX from Pi BCM14/TXD, physical 8, through off-safe buffer |
| 16 | ESP_WATCHDOG_TICK | 17 | Output to independent watchdog; emit only after control-health checks |
| 17 | MOTOR_KILL_LATCHED_N | 18 | Input status only; hardware kill works without this input |
| 18 | POWER_I2C_SDA | 21 | Bidirectional; pulls to AON 3.3 V |
| 19 | POWER_I2C_SCL | 41 | Output/open-drain; pulls to AON 3.3 V |
| 20 | POWER_FAULT_N | 39 | Input from protected rail fault circuit; pull-up to AON domain |
| 21 | PI_PWR_OFF_REQ | 40 | Output pulse to clear AON Pi latch; pull-down |
| 22 | GND_LOGIC | ground | Adjacent return for interface signals |
| 23 | SPARE | unassigned | No connection in V1 |
| 24 | GND_LOGIC | ground | Logic reference |

Pi UART and named GPIO physical positions are documented in the [official 40-pin table](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio). The proposed signal roles and ESP32 mapping are engineering choices, not Raspberry Pi or Espressif reference pinouts. GPIO39/40/41 are repurposed from pad JTAG; GPIO38 is kept free because the DevKitC-1 v1.1 RGB LED uses it. this allocation assumes service/debug over reserved USB/UART. Preserve GPIO1/2 for optional divided battery/analog diagnostics; never connect pack voltage directly. The mapping avoids GPIO47/48, which can use 1.8 V on ESP32-S3R16V module variants. [Espressif pin constraints](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf).

Use separate keyed connectors for **battery distribution**, **ESC power**, **servo supply**, and **Pi 5 V/GND**. Establish their contact count/gauge/current ratings from measured continuous and surge current; the table above assigns none of those currents to logic contacts. Supply the Pi through its supported power input during the prototype. If later using header 5 V injection, review the exact board protection/power-path schematic and avoid simultaneous power sources. Header 5 V power input exists, but is not an endorsement of an arbitrary protection bypass. [Pi header documentation](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio).

## GNSS integration and validation boundary

A MAX-M10S breakout is one compatible research lead: SparkFun specifies 3.3 V board power and UART/I2C interfaces. Validate its actual UART electrical levels and selected receiver configuration before wiring; other “GPS” boards can expose different voltage domains or RS-232. [SparkFun's own hardware documentation](https://raw.githubusercontent.com/sparkfun/SparkFun_u-blox_MAX-M10S/main/docs/hardware_overview.md). Use crossed TX/RX and common reference; UART logic compatibility does not establish position accuracy or route suitability.

u-blox emphasizes receiver sensitivity to nearby RF interference and recommends a short antenna connection with separation from other electronics. [MAX-M10S integration manual, hardware/RF sections](https://content.u-blox.com/sites/default/files/MAX-M10S_IntegrationManual_UBX-20053088.pdf). The search service indexed relevant manual sections, but full-document extraction exceeded its size limit; no unsupported numeric keepout is being taken from it. **Proposal:** reserve an antenna region away from motor/servo leads, buck inductors, Pi clocks, and Wi-Fi antennas; follow the chosen antenna's actual ground-plane/keepout specification. A GNSS patch may require ground underneath, so “keepout” does not automatically mean remove all copper. Keep an external-antenna option and compare fixes with Wi-Fi/drive/servo loads on and off. Preserve the ESP32 module's separate antenna placement instructions from its own datasheet.

Before approving a schematic/BOM: measure drive/servo stall demand and compute boot/transient demand; scope all rails at simultaneous radio/servo/compute peaks; test default-off behavior during reset, disconnected PWM, watchdog timeout, and stuck application; test kill/rearm without either CPU; verify Pi shutdown/reboot/cold-start handshakes and no backfeed; test low battery, fuse coordination, discharge time, repeated failed boots, and thermal performance. These are proposed validation tasks, not tests already performed.
