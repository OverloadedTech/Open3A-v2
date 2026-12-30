![Open3A-v2, an open-source TPU case for the Nothing Phone (3a)](images/banner.png)

# Open3A-v2

A 3D-printable TPU case for the Nothing Phone (3a) that covers as much of the back as possible. Instead of one big circle around the Glyph lights, it only opens up over the three light strips themselves.

> [!WARNING]
> **Not print-tested yet.** The design has been checked in CAD but not on a real phone. Print the [fit test](#1-print-the-fit-test) before the full case, and please [share how it went](CONTRIBUTING.md).

## Pick a version

![Slots version and dots version side by side](images/versions.png)

| | Slots | Dots |
|---|---|---|
| **Light openings** | Three slim slots, one per light strip | 26 holes of 1.8 mm along the strips |
| **Glyph lights** | Fully visible | Dimmer, more subtle |
| **Phone back covered** | about 88% | about 90% |
| **Print file** | [Open3A-v2-slots.stl](models/Open3A-v2-slots.stl) | [Open3A-v2-dots.stl](models/Open3A-v2-dots.stl) |
| **CAD file** | [Open3A-v2-slots.step](models/Open3A-v2-slots.step) | [Open3A-v2-dots.step](models/Open3A-v2-dots.step) |

Start with slots if you're unsure. For comparison, a single circle around the lights would leave about 27% of the back open.

## What protects the phone

![Inside of the case with the honeycomb air cushion](images/inside.png)

- **Back:** 3.6 mm thick, made of a 1.6 mm outer skin over a 2 mm honeycomb air cushion.
- **Corners:** thicker than the sides, with small air channels inside.
- **Screen:** a lip stands about 1.25 mm above the glass. It opens at the top so the earpiece stays clear.
- **Buttons:** all covered. The Essential Key pad sits slightly below the surface to reduce accidental presses.
- **Outside size:** 83.9 × 168.7 × 13.2 mm, about 51 g in TPU.

## Print it

### 1. Print the fit test

![Fit test piece](images/fit-test.png)

[Open3A-v2-fit-test.stl](models/Open3A-v2-fit-test.stl) is the top part of the back and uses about 16 g of TPU. Lay it on the phone and check two things:

1. **Lights:** all three strips should sit centred in their slots.
2. **Camera height:** lay a ruler across the back of the test piece. It must not touch the camera glass. If it does, build a [thicker version](#change-the-design).

### 2. Print the case

These settings are starting points:

| Setting | Value |
|---|---|
| Material | TPU 95A in an opaque colour |
| Orientation | Flat back on the bed, as the file loads |
| Supports | None |
| Layer height | 0.2 mm |
| Walls | 3 to 4 |
| Infill | 100% |

- TPU can bond very hard to smooth and PEI beds, so use a release layer such as glue stick.
- Clear TPU can spread light from the flash into your photos.

## Change the design

The case is a single Python script built on [CadQuery](https://github.com/CadQuery/cadquery).

```bash
pip install -r source/requirements.txt
python source/open3a.py
```

This writes all the models to `build/` and takes a few minutes. Common changes:

```bash
# more room for the camera
python source/open3a.py --style slots --back 4.4

# tighter fit around the phone
python source/open3a.py --style slots --clearance 0.1
```

| Option | Default | What it does |
|---|---|---|
| `--style` | `all` | `slots`, `dots`, `fit-test` or `all` |
| `--back` | `3.6` | Total back thickness in mm |
| `--skin` | `1.6` | Solid outer layer of the back in mm; the rest is honeycomb |
| `--clearance` | `0.2` | Gap around the phone per side in mm |
| `--no-step` | off | Writes STL files only |
| `--out` | `build` | Output folder |

To design something else for this phone, see the [dimension drawing and table](docs/phone-3a-dimensions.md).

## Known limits

- It fits the regular Phone (3a) only, not the (3a) Pro or (3a) Lite.
- The camera height is not published, so the 3.6 mm back is an estimate until someone measures it.
- The exact positions of the speaker and the top and bottom microphones are not confirmed. Those openings are deliberately generous.
- Expect to take the case off to reach the SIM tray.

## Contributing

Fit reports and measurements help the most right now. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE). You can use, change, share and sell it, as long as you keep the licence notice.

This is an independent project. It is not affiliated with or endorsed by Nothing Technology Limited. "Nothing", "Phone (3a)" and "Glyph" are used only to describe compatibility.
