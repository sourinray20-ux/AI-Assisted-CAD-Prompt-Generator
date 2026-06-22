# 🛠️ AI-Assisted CAD Prompt Generator

A college project that uses Google **Gemini** to turn a plain-English description of a
mechanical part into a precise, CAD-ready specification — geometry parameters, material
selection, and tolerance suggestions — ready to use in **SolidWorks** or **AutoCAD**.

## Features

- Plain-English input → structured JSON output (geometry, material, tolerances, CAD steps)
- Step-by-step modeling guidance for both **SolidWorks** and **AutoCAD**
- Lists the AI's **assumptions** and **design/manufacturability warnings** separately, so
  you know what to double-check
- One-click **JSON** and **plain-text "CAD brief"** export
- Adjustable model and temperature, with sensible engineering defaults (temperature = 0
  for precise, repeatable output)
- API key, model, and temperature all configurable via a `.env` file

## 1. Setup

```bash
cd ai-cad-prompt-generator
pip install -r requirements.txt
```

Copy the example environment file and add your key:

```bash
cp .env.example .env
```

Edit `.env`:

```
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash
GEMINI_TEMPERATURE=0
```

Get a free API key at **https://aistudio.google.com/apikey**.

## 2. Run

```bash
streamlit run app.py
```

This opens the app in your browser (usually `http://localhost:8501`).

## 3. Use it

1. Type a description of a mechanical part (or click one of the example buttons), e.g.:
   > "A circular flange, 80 mm outer diameter, with 6 evenly spaced bolt holes, used to
   > connect two sections of steel pipe carrying compressed air."
2. Click **Generate CAD Specification**.
3. Review the tabs: **Geometry**, **Material**, **Tolerances**, **CAD Steps**,
   **Assumptions & Warnings**, and **Raw JSON**.
4. Download the result as **JSON** (for further automation/scripting) or as a **.txt CAD
   brief** (to paste into your design notebook or hand to a teammate).

## Configuration reference

| Setting | .env variable | Default | Notes |
|---|---|---|---|
| API key | `GEMINI_API_KEY` | *(none)* | Required. Can also be pasted into the sidebar for a one-off session. |
| Model | `GEMINI_MODEL` | `gemini-3.5-flash` | Other options available in the sidebar dropdown: `gemini-2.5-flash`, `gemini-2.5-pro`, `gemini-2.5-flash-lite`. |
| Creativity (temperature) | `GEMINI_TEMPERATURE` | `0` | `0` = deterministic and precise (recommended for engineering specs). Adjustable 0–1 in the sidebar. |

## How it works

The app sends your description to Gemini with a system instruction that asks it to act as
a senior mechanical design engineer and return **only** a JSON object with this shape:

```
part_name, part_category,
geometry: [ {feature, value, unit, notes}, ... ],
material: {recommended_material, standard_designation, category, justification},
tolerances: [ {feature, nominal_value, tolerance, iso_fit_class, notes}, ... ],
manufacturing_process,
cad_software_instructions: {solidworks, autocad},
assumptions: [...],
warnings: [...]
```

Gemini's `response_mime_type="application/json"` setting is used to keep the output
machine-parseable, and the app parses it into the tables/tabs you see in the UI.

## Project structure

```
ai-cad-prompt-generator/
├── app.py             # Streamlit app (UI + Gemini calls)
├── requirements.txt   # Python dependencies
├── .env.example        # Template for your API key/config
└── README.md
```

## ⚠️ Important note for academic use

This tool produces a **starting draft**, not a verified engineering deliverable. Always
sanity-check dimensions, tolerances, and material choices against your actual project
requirements, relevant standards, and your instructor's guidance before using them in a
real CAD model or submission.
