# Progress

- Implemented seeded PNG generation, configurable difficulty and distortions, and JSON manifests with expected answers.
- Implemented JSON scoring for supplied predictions with exact-match and character accuracy.
- Added automated generation and scoring tests and documented both commands.
- Added a standalone HTML comparison of supplied-prediction reports with difficulty labels, sample counts, and accuracy bars.
- Added optional supplied per-image timings, mean durations in JSON and HTML, and validation for complete timing coverage.
- Added manifest replay with command-line overrides for controlled fixture variations.
- Exposed each run's saved generation settings in the HTML comparison report.
- Isolated random streams for fixture noise, lines, and glyphs so distortion comparisons keep the same expected answers. Legacy manifests retain their original randomization.
- Added a local browser form for fixture generation, preview, answer display, and PNG download.
- Added local browser visualization for one or two saved evaluation reports.
- Added a fresh-seed button while preserving deterministic generation and prediction checks.
- Added pixel-only Tesseract recognition through the local web interface and single-image CLI.
- Added browser preprocessing controls with side-by-side recognition results.
- Added seeded batch experiments for difficulty presets, individual preprocessing operations, and individual generator distortions, with JSON metrics and HTML charts.
- Verified all seven tests with Tesseract 5.5.0 and English language data, including the upscaled hard fixture that failed with page segmentation mode 7.
- Verified the live web OCR path on original and preprocessed pixels and ran 680 recognitions across 34 benchmark conditions with seed 42. Repeated 68 recognitions and verified that source pixels and predictions matched.
- Saved the full benchmark as benchmark-seed42.json and benchmark-seed42.html.
