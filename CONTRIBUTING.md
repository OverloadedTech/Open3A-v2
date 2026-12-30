# Contributing

## Report a fit

Open an issue and choose **Fit report**. The most useful reports include:

- which file you printed, plus the printer, TPU and settings
- whether the three light strips sit centred in their openings
- how far the camera glass stands out from the back of the phone, measured with calipers
- whether the buttons, speaker, microphones and charging port work with the case on
- a photo of the case on the phone

Reports that everything fits are just as welcome as problems.

## Change the design

1. Edit `source/open3a.py`. Phone measurements are at the top, case settings are in `Case.__init__`.
2. Rebuild the models: `python source/open3a.py --out models`
3. If you changed a phone measurement, update [docs/phone-3a-dimensions.md](docs/phone-3a-dimensions.md) too.
4. Open a pull request and say whether you have printed the change.

Please keep the case printable without supports, and don't add product photos or logos that belong to Nothing.

By contributing, you agree that your work is released under the [MIT License](LICENSE).
