# Project: CAPTCHA Solving Using OCR

## Objective

Develop a complete Python application that evaluates the robustness of text-based CAPTCHAs against automated solving techniques using Optical Character Recognition (OCR).

The project is intended for cybersecurity research in a controlled environment, using locally generated CAPTCHA images.

## Functional requirements

### 1. CAPTCHA generation
- Implement a CAPTCHA generator that produces images containing random alphanumeric characters.
- Support configurable difficulty levels.
- Introduce visual distortions such as rotation, noise, lines, overlapping characters and background interference.
- Keep the correct answer for each generated CAPTCHA to evaluate OCR accuracy.

### 2. Automated CAPTCHA solving
- Implement an OCR-based solver using an existing library such as Tesseract or EasyOCR.
- Allow image preprocessing to improve recognition accuracy.
- Experiment with techniques such as grayscale conversion, thresholding, noise reduction and resizing.
- Compare recognition performance with and without preprocessing.

### 3. Web interface
Develop a simple web application that allows users to:
- Generate a CAPTCHA.
- Display the generated image.
- Attempt to solve it automatically using OCR.
- Display the predicted text and the correct answer.
- Indicate whether the CAPTCHA was solved successfully.
- Adjust CAPTCHA difficulty and OCR preprocessing settings.

### 4. Performance evaluation
- Automatically generate and evaluate batches of CAPTCHA images.
- Calculate the percentage of correctly solved CAPTCHAs.
- Measure average processing time.
- Compare accuracy across difficulty levels.
- Compare preprocessing strategies.
- Display results using charts and tables.

### 5. Reproducible experiments
- Allow experiments to use fixed random seeds.
- Save experiment results in CSV or JSON format.
- Provide automated tests for the main components.

## Technical requirements

- Use Python for the CAPTCHA generator and OCR solver.
- Choose a lightweight web framework such as Flask or FastAPI.
- Keep CAPTCHA generation, OCR processing and the web interface logically separated.
- Provide a README with installation instructions and examples.
- Avoid unnecessary complexity.

## Autonomy

Work as an autonomous software engineer.

Make technical decisions independently, implement the complete project, run tests and fix errors.

Only ask questions when a functional requirement is genuinely ambiguous. Do not interrupt me for technical implementation decisions.

Continue until the application is functional and the experiments can be reproduced.
