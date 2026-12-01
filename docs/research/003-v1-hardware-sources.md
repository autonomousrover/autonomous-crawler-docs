# V1 hardware sources and integration shortlist

Research date: 2026-11-30, America/Chicago. Status: sourced candidates for evaluation; **no hardware selection or purchase is approved by this note**. This supplements the [engineering handoff](../engineering-handoff.md), [architecture](../architecture.md), and [hardware inventory](../hardware.md). Earlier assistant estimates remain historical hypotheses.

## Practical baseline to evaluate

Use a small ready-to-run crawler, an **ESP32-S3-DevKitC-1-N8R8 development board**, and a complete GNSS breakout as the provisional baseline for a supervised first experiment. This aligns with the [draft power/carrier signal allocation](004-power-controls-sources.md), subject to exact board-revision and interface checks below. Wi-Fi is the v1 communications scope; cellular is a later option. Keep Raspberry Pi as a secondary candidate if camera processing later requires it. These are project proposals, not demonstrated capabilities of an assembled vehicle.

The least expensive current manufacturer listings found were the brushed Redcat Ascent-18 HS and brushed FMS FCX24S Power Wagon S. Both are miniature platforms; packaging, added payload, usable traction, endurance, and safe stopping must be measured. Their stock motor-control interface is an unresolved integration dependency. [Redcat product](https://www.redcatracing.com/products/redcat-ascent-18-crawler-1-18-rock-crawler), [FMS product](https://www.fmshobby.com/products/1-24-power-wagon-fcx24).

## Two inexpensive chassis candidates

Manufacturer prices below were displayed when checked, in USD, before shipping/tax. Sales and the selected color/region can change. They are not total autonomy-system costs.

| Parameter | Redcat Ascent-18 HS, brushed | FMS FCX24S Power Wagon S RTR, brushed |
| --- | --- | --- |
| Exact current listing | Ascent-18 1/18 brushed; current page describes High Steer geometry. [Redcat](https://www.redcatracing.com/products/redcat-ascent-18-crawler-1-18-rock-crawler) | Yellow selected: SKU `FMS12401RTRYLV2S`; do not substitute brushless or another FCX24 revision. [FMS](https://www.fmshobby.com/products/1-24-power-wagon-fcx24) |
| Displayed price | $103.99 sale; $129.99 regular. [Redcat](https://www.redcatracing.com/products/redcat-ascent-18-crawler-1-18-rock-crawler) | $99.99 sale; $159.99 regular. [FMS](https://www.fmshobby.com/products/1-24-power-wagon-fcx24) |
| Length × width × height | 218 × 130 × 114 mm. [Redcat](https://www.redcatracing.com/products/redcat-ascent-18-crawler-1-18-rock-crawler) | 210 × 124 × 132 mm, from the manual linked by the current listing. [FMS manual, printed p. 7](https://cdn-files.myshopline.com/file/store/1772248208561/475438ebf2014fcb807b50de30ba6989.pdf#page=8) |
| Wheelbase | 155 mm. [Redcat](https://www.redcatracing.com/products/redcat-ascent-18-crawler-1-18-rock-crawler) | 138 mm. [FMS manual, p. 7](https://cdn-files.myshopline.com/file/store/1772248208561/475438ebf2014fcb807b50de30ba6989.pdf#page=8) |
| Tire outside diameter | 60 mm; page separately lists wheel diameter 25.5 mm. [Redcat](https://www.redcatracing.com/products/redcat-ascent-18-crawler-1-18-rock-crawler) | 60 mm diameter × 20 mm width. [FMS manual, p. 7](https://cdn-files.myshopline.com/file/store/1772248208561/475438ebf2014fcb807b50de30ba6989.pdf#page=8) |
| Published ground clearance | 42 mm. [Redcat](https://www.redcatracing.com/products/redcat-ascent-18-crawler-1-18-rock-crawler) | 26 mm. [FMS manual, p. 7](https://cdn-files.myshopline.com/file/store/1772248208561/475438ebf2014fcb807b50de30ba6989.pdf#page=8) |
| Mass / payload rating | Not found in the checked manufacturer page; measure. | Whole-vehicle mass and payload rating not found in the checked page/manual; measure. |
| Motor | RC180 brushed. [Redcat](https://www.redcatracing.com/products/redcat-ascent-18-crawler-1-18-rock-crawler) | 130 brushed, two-speed gearbox. [FMS](https://www.fmshobby.com/products/1-24-power-wagon-fcx24) |
| Included drive battery | 2S LiPo, nominal 7.4 V, 750 mAh; USB charger included. [Redcat](https://www.redcatracing.com/products/redcat-ascent-18-crawler-1-18-rock-crawler) | 2S LiPo, nominal 7.4 V, 380 mAh; USB charger included. [FMS manual, p. 7](https://cdn-files.myshopline.com/file/store/1772248208561/475438ebf2014fcb807b50de30ba6989.pdf#page=8) |
| Stock electronics | Combined brushed ESC/receiver. [Redcat](https://www.redcatracing.com/products/redcat-ascent-18-crawler-1-18-rock-crawler) | G3 transmitter/R3A receiver with ESC; R3A manual specifies PWM **outputs**, 2S input and 5 V/1 A BEC. [FMS manual, pp. 7, 17](https://cdn-files.myshopline.com/file/store/1772248208561/475438ebf2014fcb807b50de30ba6989.pdf#page=18) |

**Control-interface gap:** neither checked source establishes an external ESP32-compatible throttle command input on its stock combined receiver/ESC. PWM servo outputs do not establish a PWM throttle input. Proposed next step: inspect the actual connectors and schematic, or evaluate a separate brushed ESC with a documented external command interface. Verify servo voltage, signal levels, pulse timing, neutral/brake/reverse behavior, watchdog behavior, and manual override before powered driving. No replacement ESC or direct wiring is approved here.

**Model-revision caution:** FMS sells both brushed and brushless products with similar names. The currently linked brushed manual calls the vehicle FCX24 and shows the dimensions above. Treat those as manufacturer-published starting values for that listing and confirm the received revision. The separate brushless listing specifies 237 × 126 × 126 mm, 139 mm wheelbase and a 1212 3200KV motor at $229.99; those values do not belong to the brushed candidate. [FMS brushless product](https://www.fmshobby.com/products/fms-1-24-fcx24-power-wagon-brushless-rtr).

## DigiKey electronics ordering references

These are catalog purchasing references, not an inventory reservation. Exact part identities were found in DigiKey-indexed listings, but live DigiKey product retrieval returned HTTP 403. **Current DigiKey price, stock and delivery dates were not independently verified; recheck before ordering.** Cached search quantities and prices are deliberately omitted.

| Role | Exact manufacturer part / DigiKey ordering reference | Integration distinction |
| --- | --- | --- |
| Provisional ESP32-S3 baseline | Espressif `ESP32-S3-DEVKITC-1-N8R8`; DigiKey `1965-ESP32-S3-DEVKITC-1-N8R8-ND`. [DigiKey product](https://www.digikey.com/en/products/detail/espressif-systems/ESP32-S3-DEVKITC-1-N8R8/15295894) | Manufacturer identifies WROOM-1-N8R8, 8 MB quad-SPI flash and 8 MB octal-SPI PSRAM; development board includes headers and USB interfaces. [Espressif v1.0 guide](https://documentation.espressif.com/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.0.html) |
| Smaller alternative, requires redesign | Seeed Studio `113991054`, XIAO ESP32C3; DigiKey `1597-113991054-ND`. [DigiKey product](https://www.digikey.com/en/products/detail/seeed-technology-co-ltd/113991054/16652880) | A complete development board; listing identifies included external antenna and unsoldered headers. [DigiKey listing](https://www.digikey.com/en/products/detail/seeed-technology-co-ltd/113991054/16652880) |
| C3 bench alternative, not S3 pin-compatible | Espressif `ESP32-C3-DEVKITM-1-N4X`; DigiKey `1965-ESP32-C3-DEVKITM-1-N4X-ND`. [DigiKey product](https://www.digikey.com/en/products/detail/espressif-systems/ESP32-C3-DEVKITM-1-N4X/25587617) | Current manufacturer variant has 4 MB flash and PCB antenna; pin headers, USB programming and onboard regulation simplify bench work. [Espressif guide](https://documentation.espressif.com/esp-dev-kits/en/latest/esp32c3/esp32-c3-devkitm-1/index.html) |
| Complete GNSS breakout candidate | SparkFun manufacturer part `18037`, branded SKU `GPS-18037`, MAX-M10S Qwiic breakout; DigiKey `1568-18037-ND`. [DigiKey product](https://www.digikey.com/en/products/detail/sparkfun-electronics/18037/16719314), [SparkFun identity](https://www.sparkfun.com/sparkfun-gnss-receiver-breakout-max-m10s-qwiic.html) | Populated breakout with SMA antenna connector; external GNSS antenna must be added. [SparkFun assembly](https://docs.sparkfun.com/SparkFun_u-blox_MAX-M10S/hardware_assembly/) |
| Raw GNSS module reference, not the v1 breakout | u-blox `MAX-M10S-00B`; cut-tape DigiKey `672-MAX-M10S-00BCT-ND`. [DigiKey product](https://www.digikey.com/en/products/detail/u-blox/MAX-M10S-00B/15712909) | Surface-mount module, not a plug-in development board; antenna connector absent. A lower module price would not cover carrier PCB/RF/power integration. [DigiKey package description](https://www.digikey.com/en/products/detail/u-blox/MAX-M10S-00B/15712909) |

### ESP32-S3 board constraints and carrier compatibility

Espressif exposes the proposed carrier signals on the DevKitC-1 headers. Reserve GPIO19/20 for native USB and GPIO43/44 for UART0 service. With octal-memory modules, GPIO35–37 are unavailable externally. The onboard RGB LED uses GPIO48 on v1.0 but **GPIO38 on v1.1**; the SKU alone must not be treated as proof of PCB revision. Use the carrier's revised I²C SCL allocation **GPIO41**, not GPIO38, to avoid that LED circuit. GPIO39/40/41 repurpose pad-JTAG signals, so use the reserved USB/UART service path instead. These are GPIO numbers, not connector positions. [Espressif v1.1 header/revision guide](https://documentation.espressif.com/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html).

Keep boot-strapping GPIO0/3/45/46 off vehicle control loads, and verify the exact memory variant before routing. [Espressif chip datasheet](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf). Power the development board by one supported scheme: USB, regulated 5 V header input, or regulated 3.3 V header input. Review simultaneous USB/debug power with the carrier to prevent competing supplies; raw 2S power is not a supported board input. [Espressif board power options](https://documentation.espressif.com/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html). The draft 24-position carrier connector is a logical interface, not the DevKit's header footprint; it needs a verified adapter/netlist.

The smaller XIAO manufacturer specifies 21 × 17.8 mm and 11 GPIO, with UART/I²C/SPI and PWM. **It cannot implement the draft S3 carrier's 19 separate signal lines directly:** reducing functions, adding a suitable I/O expander, and redesigning the pin map would be necessary. It is not a drop-in baseline replacement. Its inputs are 5 V VIN or nominal 3.7 V BAT; do not connect the crawler's 2S pack directly. Its listed 75 mA Wi-Fi active current is typical, not a rover or peak-current budget. [Seeed specifications](https://wiki.seeedstudio.com/XIAO_ESP32C3_Getting_Started/).

For an initial bench hookup, propose regulated power, common ground, and a 3.3 V GNSS UART or I²C connection. The SparkFun board requires 3.3 V, provides UART/I²C rather than SPI, and defaults UART to 38400 baud; its I²C pull-up jumpers are open by default. Confirm pull-ups and pin mapping. It is approximately 1.74 × 1.20 inches including SMA, so include connector and cable space in CAD. [SparkFun hardware overview](https://docs.sparkfun.com/SparkFun_u-blox_MAX-M10S/hardware_overview/).

The required GNSS antenna is additional hardware. SparkFun's assembly example uses a separate SMA patch antenna; choose its cable length, mounting, antenna bias compatibility and supply draw deliberately. The ESP32 Wi-Fi antenna is not a substitute for the GNSS antenna. [SparkFun assembly instructions](https://docs.sparkfun.com/SparkFun_u-blox_MAX-M10S/hardware_assembly/).

## GNSS capability and limits

The current MAX-M10S datasheet is UBX-20035208 R08, dated 2026-01-30. It specifies multi-GNSS position accuracy of **1.5 m CEP**, under a 50% circular-error, 24-hour static test with specified signal levels and satellite counts. This is not a maximum error bound, centimeter precision, or measured performance on this trail. Dynamic-heading accuracy is specified at 30 m/s, so do not apply that heading figure to a stationary or slowly crawling rover. [u-blox datasheet, pp. 4–5](https://content.u-blox.com/sites/default/files/MAX-M10S_DataSheet_UBX-20035208.pdf#page=4).

Power depends on configuration. At 3.0 V, default GPS/Galileo/BeiDou continuous tracking lists 9.5 mA on VCC plus 2.3 mA on V_IO; startup inrush can reach 100 mA. These are module values, not the breakout, external antenna and regulator total. The default three-constellation navigation rate is 3 Hz in this revision; higher rates require configuration and can change the power budget. [u-blox datasheet, pp. 4, 12–13](https://content.u-blox.com/sites/default/files/MAX-M10S_DataSheet_UBX-20035208.pdf#page=13).

Project inference: use this receiver for coarse global progress and logged experiments. No precise route-tracking guarantee follows from the specification. Measure repeatability, dropout duration and error at surveyed checkpoints in open sky and under the actual canopy, with the installed antenna and motor running. Route clearance, map error, localization uncertainty and control error must be evaluated together. Local sensing, motion estimation or a higher-precision positioning system remains a separate design decision.

## Measurements and procurement gaps

Before a bill of materials becomes purchase-ready, resolve:

1. Exact chassis revision, whole-vehicle mass with battery, added-payload allowance, mounting envelope, center of mass, steering limits and suspension sweep.
2. Drive/servo connectors and polarity; stall/startup current, BEC capacity, regulated-rail demand and low-voltage behavior. The included battery capacity does not establish autonomy endurance.
3. Documented ESC command interface and a tested stop/manual-override path; motor and servo power must not be supplied by MCU GPIO.
4. GNSS antenna part, mount, cable mass and connector clearance; current DigiKey availability; required headers, Qwiic-to-wire adapter or UART leads.
5. Measured Wi-Fi coverage and link-loss behavior. Cellular, solar charging hardware, camera and Raspberry Pi remain subsequent sizing decisions.

## Source preservation record

This file is a selective factual summary of manufacturer pages/manuals and distributor catalog identities, researched with the repository's research skill. No original transcript, purchased hardware, test data or complete manufacturer document is represented as newly available project evidence.

The FMS PDF was retrieved from the **Manual** link on its current brushed product page and visually checked at printed page 7 (PDF page 8), because text extraction had font-encoding errors. Its publication/revision date was not identifiable in the checked material. Retrieval fingerprint: SHA-256 `d1c4dfe515d8936e716d7b69e03cae6c840683c0f45726a79d0f8291e3a739da`. [Manufacturer-linked original PDF](https://cdn-files.myshopline.com/file/store/1772248208561/475438ebf2014fcb807b50de30ba6989.pdf). The original remains externally hosted; this note preserves its provenance and relevant parameter summary, not a full copied manual.

Manufacturer web pages without explicit revision dates were checked on the research date above. DigiKey search-index content established catalog identity only; HTTP 403 prevented live commercial verification. Source availability, specifications and sale prices should be rechecked at procurement.
