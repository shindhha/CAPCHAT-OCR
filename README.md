# Offline OCR benchmark

Generate labeled synthetic CAPTCHA images, recognize their text locally with Tesseract, and measure accuracy across distortion and preprocessing settings. Use Python 3.10 or newer and Tesseract 5 with English language data. On Debian or Ubuntu, install the engine with `sudo apt install tesseract-ocr tesseract-ocr-eng`. For other platforms, see the [Tesseract installation guide](https://tesseract-ocr.github.io/tessdoc/Installation.html).

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python3 captcha.py new-fixtures --seed 42 --count 2 --difficulty hard
python3 -m unittest -v
```

The generator creates a new directory of PNGs and a manifest containing the settings and expected answers. Run `python3 captcha.py --help` for font, size, spacing, rotation, distortion, noise, and interference-line controls. Use the same seed, inputs, font file, and Pillow environment to reproduce a batch.

Supply predictions as a JSON object keyed by image filename, such as `{"000000.png":"ABC123","000001.png":""}`. Use an empty string for an image with no prediction.

```sh
python3 evaluate.py fixtures/manifest.json predictions.json > results.json
```

The report includes case-sensitive exact-match accuracy and mean character accuracy. Each image's character accuracy is one minus the Levenshtein distance divided by the longer string's length.

Compare reports from different datasets or prediction methods in a browser.

```sh
python3 compare.py easy-results.json hard-results.json > comparison.html
```

Open `comparison.html` to see sample counts and accuracy bars alongside the exact percentages. Use distinct report filenames to identify the prediction methods.

If you recorded processing times, pass `--timings timings.json` to the scorer.
The timing file maps every image filename to its duration in milliseconds, for
example `{"000000.png":12.5,"000001.png":15}`. The JSON retains each measured
duration, and the comparison shows the mean across all images.

Replay a manifest's generation settings into a new directory.

```sh
python3 captcha.py replayed --replay fixtures/manifest.json
python3 captcha.py comparison-fixtures --replay fixtures/manifest.json --rotation 0
```

Explicit options override the saved settings. A custom font must still be
available at the path recorded in the manifest.

Expand a report under **Run settings** to inspect the seed, font,
dimensions, and distortion parameters recorded for that run.

New batches use paired randomization. With the same seed and text length,
varying noise or line counts preserves the expected answers and glyph
transformations across the batch. Manifests created before this change replay
with the legacy randomization.

Start the local browser interface with `python3 app.py` and open
`http://127.0.0.1:8000`. The form generates one fixture at a time, shows the
expected answer, and offers a PNG download. Leave distortion controls blank
to use the difficulty preset. Use the CLI for custom font files and batches.

Select **Run OCR** to see the recognized text, exact-match result, and elapsed time for the displayed fixture. Enable any preprocessing control to see a second result for the same fixture. Thresholding converts its input to grayscale as part of applying the threshold.

Select **View evaluation results** in the web interface and paste one or two
JSON reports from the benchmark or scorer to view their accuracy, timings, and settings.

**New CAPTCHA** chooses and displays a fresh seed. **Generate with seed** uses
the displayed seed and settings so you can reproduce a fixture.

## Run OCR and benchmark it

```sh
python3 ocr.py fixtures/000000.png --grayscale --scale 2 --denoise --contrast 1.5 --threshold 128
python3 experiment.py --seed 42 --count 20 > experiment.json
python3 compare.py experiment.json > experiment.html
```

The single-image command accepts a local fixture or an image explicitly provided for testing.
Omit all flags to measure recognition on the original pixels. The OCR engine
receives a PNG rebuilt from pixels over standard input. The application scores
the recognized text against the ground truth after OCR returns. Tesseract runs
in raw-line mode (page segmentation mode 13) with the fixture alphabet, and the application removes
whitespace from its output. Timing includes preprocessing, PNG encoding, and
the Tesseract subprocess.

The batch command runs the raw baseline, each preprocessing operation on its
own, and the combined pipeline on paired fixtures at every difficulty. It also
runs the raw OCR baseline with each active generator distortion disabled in
turn. Use `--difficulty easy medium` to select presets. The JSON includes every
prediction, edit distance, duration, source pixel SHA-256, and condition's settings. Compare a
condition against the raw preset row at the same difficulty to isolate its
effect. To replay input pixels, keep the seed, generator code, Python and Pillow
versions fixed. Keep Tesseract and its English model fixed when comparing
recognition results. Timing varies between runs.

## Browser statistics dashboard

Start the existing local app with `python app.py` and open
`http://127.0.0.1:8000/statistics`. Choose **Load seed 42 example** to see
34 conditions and 680 recorded attempts, or select several saved JSON reports
(up to 32 MB total) and choose **Analyze selected files**.

The dashboard works with batch benchmark JSON and individual scoring reports.
It reports exact matches with Wilson 95% confidence intervals, attempt counts,
mean character similarity, and median and nearest-rank p95 processing time
over timed attempts. Matching configurations can be grouped across seeds.
Duplicate source-pixel hashes within a group are counted once; conflicting
outcomes are flagged. If a duplicate has different timings, the first is used.
Reports without recognition-method provenance stay separate.

Conditions can share images: their total is not an independent sample size.
The intervals assume independent attempts within each condition and are not a
paired significance test. **Download stats JSON** exports the computed summary.

The dashboard calculates statistics on the local server from saved results;
it does not run OCR, contact websites, or save the imported reports. No
Windows executable is needed.

## Research and methodology references

- [Bursztein et al., *How Good Are Humans at Solving CAPTCHAs? A Large Scale Evaluation* (IEEE S&P, 2010)](https://theory.stanford.edu/people/jcm/papers/captcha-study-oakland10.pdf).
  Use the human completion and timing measurements as a model for a usability arm; these results are not directly comparable to the local synthetic fixtures.
- [Searles et al., *An Empirical Study & Evaluation of Modern CAPTCHAs* (USENIX Security, 2023)](https://www.usenix.org/conference/usenixsecurity23/presentation/searles).
  Motivates measuring time, completion, and task abandonment separately rather than relying on success rate alone.
- [Brown, Cai, and DasGupta, *Interval Estimation for a Binomial Proportion* (Statistical Science, 2001)](https://doi.org/10.1214/ss/1009213286).
  Statistical justification for Wilson intervals, including small samples and observed rates near zero or one.
- [W3C, *Inaccessibility of CAPTCHA*](https://www.w3.org/TR/turingtest/).
  Accessibility guidance for evaluating the barrier a challenge puts in front of legitimate users.
