"""
AI-Assisted CAD Prompt Generator
---------------------------------
Converts a plain-English description of a mechanical part into a
structured, CAD-ready specification: geometry parameters, material
selection, tolerance suggestions, and step-by-step modeling notes for
SolidWorks / AutoCAD.

LLM backend : Google Gemini (via the official `google-genai` SDK)
Frontend    : Streamlit
"""

import io
import json
import os
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError

# --------------------------------------------------------------------------
# Configuration (defaults come from .env, but can be overridden in the UI)
# --------------------------------------------------------------------------
load_dotenv()  # reads .env in the working directory, if present

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
DEFAULT_TEMPERATURE = float(os.getenv("GEMINI_TEMPERATURE", "0"))
API_KEY_FROM_ENV = os.getenv("GEMINI_API_KEY", "")

AVAILABLE_MODELS = [
    "gemini-3.5-flash",
    "gemini-2.5-flash",
    "gemini-2.5-pro",
    "gemini-2.5-flash-lite",
]

EXAMPLE_PROMPTS = {
    "Shaft with keyway": (
        "A cylindrical steel shaft, about 50 mm long and 12 mm diameter, "
        "with a keyway slot near one end, used inside a low-load gearbox."
    ),
    "L-shaped motor bracket": (
        "An L-shaped aluminum mounting bracket for a small 12V DC motor, "
        "with two bolt holes on each face for M4 screws."
    ),
    "Hex bolt": (
        "A standard hex head bolt, roughly M8 thread, 40 mm long, for "
        "outdoor structural use exposed to rain."
    ),
    "Gear housing": (
        "A rectangular gearbox housing made of cast aluminum that needs "
        "to enclose two spur gears and have a removable top cover."
    ),
}

SYSTEM_INSTRUCTION = """You are a senior mechanical design engineer and CAD specialist who \
helps engineering students turn plain-English part descriptions into precise, \
CAD-ready specifications.

Given a description of a mechanical part, respond with ONLY a single valid JSON \
object (no markdown fences, no commentary, no leading/trailing text) matching \
EXACTLY this schema:

{
  "part_name": "short descriptive name for the part",
  "part_category": "e.g. Shaft, Bracket, Gear, Housing, Fastener, Flange, Plate, etc.",
  "geometry": [
    {
      "feature": "name of the geometric feature, e.g. Overall Length",
      "value": "numeric or descriptive value",
      "unit": "mm / in / deg / etc.",
      "notes": "short clarifying note"
    }
  ],
  "material": {
    "recommended_material": "e.g. AISI 1045 Carbon Steel",
    "standard_designation": "relevant ASTM / ISO / SAE standard or grade",
    "category": "e.g. Metal - Carbon Steel, Polymer - Thermoplastic, etc.",
    "justification": "why this material fits the described use case"
  },
  "tolerances": [
    {
      "feature": "dimension or feature the tolerance applies to",
      "nominal_value": "nominal dimension, with unit",
      "tolerance": "e.g. +/-0.05 mm",
      "iso_fit_class": "ISO 286 fit class if relevant, else 'N/A'",
      "notes": "short clarifying note"
    }
  ],
  "manufacturing_process": "recommended manufacturing process(es), briefly justified",
  "cad_software_instructions": {
    "solidworks": "step-by-step feature-tree guidance (Sketch, Extrude, Fillet, Hole Wizard, etc.) with concrete parameter values",
    "autocad": "step-by-step 2D/3D command guidance (e.g. CIRCLE, EXTRUDE, FILLET, DIMLINEAR) with concrete parameter values"
  },
  "assumptions": ["list any dimension or spec the user did not provide and that you had to assume"],
  "warnings": ["list any design, manufacturability, or safety concerns worth flagging"]
}

Rules:
- Use realistic, industry-standard values and units. Default to millimeters unless the user clearly implies imperial units.
- Use real tolerance standards where relevant (ISO 286, ANSI/ASME B4.1, etc.).
- Be quantitative and specific rather than vague; a CAD program needs concrete numbers.
- If the user's description is ambiguous or incomplete, make a reasonable engineering assumption and record it in "assumptions" rather than leaving fields blank.
- Output strictly valid JSON and nothing else."""


# --------------------------------------------------------------------------
# Gemini call
# --------------------------------------------------------------------------
def generate_cad_spec(description: str, api_key: str, model: str, temperature: float) -> dict:
    """Calls the Gemini API and returns the parsed CAD specification dict."""
    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model=model,
        contents=f"Mechanical part description:\n{description}",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=temperature,
            response_mime_type="application/json",
        ),
    )

    raw_text = response.text or ""
    cleaned = raw_text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    data = json.loads(cleaned)
    return data, raw_text


# --------------------------------------------------------------------------
# Report formatting (for the downloadable .txt CAD brief)
# --------------------------------------------------------------------------
def build_text_report(spec: dict, description: str) -> str:
    lines = []
    lines.append("=" * 70)
    lines.append("AI-ASSISTED CAD PROMPT GENERATOR - SPECIFICATION SHEET")
    lines.append("=" * 70)
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("")
    lines.append("ORIGINAL DESCRIPTION")
    lines.append("-" * 70)
    lines.append(description.strip())
    lines.append("")
    lines.append(f"PART NAME: {spec.get('part_name', 'N/A')}")
    lines.append(f"CATEGORY : {spec.get('part_category', 'N/A')}")
    lines.append("")

    lines.append("GEOMETRY PARAMETERS")
    lines.append("-" * 70)
    for g in spec.get("geometry", []):
        lines.append(f"  - {g.get('feature', '')}: {g.get('value', '')} {g.get('unit', '')}"
                     f"  ({g.get('notes', '')})".rstrip())
    lines.append("")

    mat = spec.get("material", {})
    lines.append("MATERIAL SPECIFICATION")
    lines.append("-" * 70)
    lines.append(f"  Recommended : {mat.get('recommended_material', 'N/A')}")
    lines.append(f"  Standard    : {mat.get('standard_designation', 'N/A')}")
    lines.append(f"  Category    : {mat.get('category', 'N/A')}")
    lines.append(f"  Why         : {mat.get('justification', 'N/A')}")
    lines.append("")

    lines.append("TOLERANCE SUGGESTIONS")
    lines.append("-" * 70)
    for t in spec.get("tolerances", []):
        lines.append(f"  - {t.get('feature', '')}: {t.get('nominal_value', '')} "
                     f"{t.get('tolerance', '')}  [Fit: {t.get('iso_fit_class', 'N/A')}]")
        if t.get("notes"):
            lines.append(f"      note: {t.get('notes')}")
    lines.append("")

    lines.append("MANUFACTURING PROCESS")
    lines.append("-" * 70)
    lines.append(f"  {spec.get('manufacturing_process', 'N/A')}")
    lines.append("")

    cad = spec.get("cad_software_instructions", {})
    lines.append("SOLIDWORKS MODELING STEPS")
    lines.append("-" * 70)
    lines.append(f"  {cad.get('solidworks', 'N/A')}")
    lines.append("")

    lines.append("AUTOCAD MODELING STEPS")
    lines.append("-" * 70)
    lines.append(f"  {cad.get('autocad', 'N/A')}")
    lines.append("")

    if spec.get("assumptions"):
        lines.append("ASSUMPTIONS MADE BY THE AI")
        lines.append("-" * 70)
        for a in spec["assumptions"]:
            lines.append(f"  - {a}")
        lines.append("")

    if spec.get("warnings"):
        lines.append("WARNINGS / DESIGN NOTES")
        lines.append("-" * 70)
        for w in spec["warnings"]:
            lines.append(f"  - {w}")
        lines.append("")

    lines.append("=" * 70)
    lines.append("Generated with Gemini for educational / CAD-prep purposes.")
    lines.append("Always verify dimensions, tolerances, and material choices")
    lines.append("against your project requirements and instructor guidance")
    lines.append("before finalizing a real design.")
    lines.append("=" * 70)
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Streamlit UI
# --------------------------------------------------------------------------
st.set_page_config(page_title="AI-Assisted CAD Prompt Generator", page_icon="🛠️", layout="wide")

if "spec" not in st.session_state:
    st.session_state.spec = None
if "raw_text" not in st.session_state:
    st.session_state.raw_text = None
if "last_description" not in st.session_state:
    st.session_state.last_description = ""

st.title("🛠️ AI-Assisted CAD Prompt Generator")
st.caption(
    "Describe a mechanical part in plain English. Gemini translates it into "
    "CAD-ready geometry parameters, material specs, and tolerance suggestions "
    "for SolidWorks or AutoCAD."
)

# ---- Sidebar: settings -----------------------------------------------------
with st.sidebar:
    st.header("⚙️ Settings")

    api_key_input = st.text_input(
        "Gemini API key",
        value=API_KEY_FROM_ENV,
        type="password",
        help="Loaded from .env (GEMINI_API_KEY) by default. You can override it here for this session only.",
    )

    model = st.selectbox(
        "Model",
        options=AVAILABLE_MODELS if DEFAULT_MODEL in AVAILABLE_MODELS else [DEFAULT_MODEL] + AVAILABLE_MODELS,
        index=0,
        help="Default comes from GEMINI_MODEL in .env.",
    )

    temperature = st.slider(
        "Creativity (temperature)",
        min_value=0.0,
        max_value=1.0,
        value=DEFAULT_TEMPERATURE,
        step=0.05,
        help="0 = fully deterministic and precise (recommended for CAD specs). "
             "Higher values add variability. Default comes from GEMINI_TEMPERATURE in .env.",
    )

    st.divider()
    if api_key_input:
        st.success("API key loaded ✅")
    else:
        st.warning("No API key found. Add GEMINI_API_KEY to a .env file, or paste one above.")

    st.divider()
    st.caption(
        "Get a free Gemini API key at "
        "[aistudio.google.com/apikey](https://aistudio.google.com/apikey)."
    )

# ---- Main: input ------------------------------------------------------------
st.subheader("1. Describe the part")

cols = st.columns(len(EXAMPLE_PROMPTS))
for col, (label, text) in zip(cols, EXAMPLE_PROMPTS.items()):
    if col.button(label, use_container_width=True):
        st.session_state.last_description = text

description = st.text_area(
    "Plain-English description",
    value=st.session_state.last_description,
    height=120,
    placeholder="e.g. A circular flange, 80 mm outer diameter, with 6 evenly spaced bolt holes, "
                "used to connect two sections of steel pipe carrying compressed air.",
)

generate_clicked = st.button("🚀 Generate CAD Specification", type="primary")

# ---- Generation --------------------------------------------------------
if generate_clicked:
    if not api_key_input:
        st.error("Please provide a Gemini API key (via .env or the sidebar) before generating.")
    elif not description.strip():
        st.error("Please describe the part first.")
    else:
        st.session_state.last_description = description
        with st.spinner(f"Asking {model} to draft the CAD specification..."):
            try:
                spec, raw_text = generate_cad_spec(description, api_key_input, model, temperature)
                st.session_state.spec = spec
                st.session_state.raw_text = raw_text
            except APIError as e:
                st.session_state.spec = None
                st.error(f"Gemini API error: {e}")
            except json.JSONDecodeError:
                st.session_state.spec = None
                st.error(
                    "The model did not return valid JSON. Try again, or lower the "
                    "temperature for more reliable structured output."
                )
                with st.expander("Show raw model output"):
                    st.code(st.session_state.raw_text or "")
            except Exception as e:  # noqa: BLE001
                st.session_state.spec = None
                st.error(f"Unexpected error: {e}")

# ---- Results -------------------------------------------------------------
spec = st.session_state.spec
if spec:
    st.divider()
    st.subheader("2. Generated specification")

    top1, top2 = st.columns(2)
    top1.metric("Part name", spec.get("part_name", "N/A"))
    top2.metric("Category", spec.get("part_category", "N/A"))

    tab_geo, tab_mat, tab_tol, tab_cad, tab_notes, tab_json = st.tabs(
        ["📐 Geometry", "🧱 Material", "📏 Tolerances", "💻 CAD Steps", "📝 Assumptions & Warnings", "🔧 Raw JSON"]
    )

    with tab_geo:
        geo = spec.get("geometry", [])
        if geo:
            st.dataframe(
                [{"Feature": g.get("feature", ""), "Value": g.get("value", ""),
                  "Unit": g.get("unit", ""), "Notes": g.get("notes", "")} for g in geo],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No geometry parameters returned.")

    with tab_mat:
        mat = spec.get("material", {})
        c1, c2 = st.columns(2)
        c1.markdown(f"**Recommended material**\n\n{mat.get('recommended_material', 'N/A')}")
        c2.markdown(f"**Standard / grade**\n\n{mat.get('standard_designation', 'N/A')}")
        c1.markdown(f"**Category**\n\n{mat.get('category', 'N/A')}")
        c2.markdown(f"**Why this material**\n\n{mat.get('justification', 'N/A')}")
        st.markdown(f"**Suggested manufacturing process**\n\n{spec.get('manufacturing_process', 'N/A')}")

    with tab_tol:
        tol = spec.get("tolerances", [])
        if tol:
            st.dataframe(
                [{"Feature": t.get("feature", ""), "Nominal": t.get("nominal_value", ""),
                  "Tolerance": t.get("tolerance", ""), "ISO Fit Class": t.get("iso_fit_class", ""),
                  "Notes": t.get("notes", "")} for t in tol],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No tolerance suggestions returned.")

    with tab_cad:
        cad = spec.get("cad_software_instructions", {})
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**SolidWorks**")
            st.write(cad.get("solidworks", "N/A"))
        with c2:
            st.markdown("**AutoCAD**")
            st.write(cad.get("autocad", "N/A"))

    with tab_notes:
        assumptions = spec.get("assumptions", [])
        warnings = spec.get("warnings", [])
        st.markdown("**Assumptions made by the AI**")
        if assumptions:
            for a in assumptions:
                st.markdown(f"- {a}")
        else:
            st.caption("None reported.")
        st.markdown("**Warnings / design notes**")
        if warnings:
            for w in warnings:
                st.markdown(f"- {w}")
        else:
            st.caption("None reported.")

    with tab_json:
        st.json(spec)

    st.divider()
    st.subheader("3. Export")
    json_bytes = json.dumps(spec, indent=2).encode("utf-8")
    txt_bytes = build_text_report(spec, st.session_state.last_description).encode("utf-8")

    d1, d2 = st.columns(2)
    d1.download_button(
        "⬇️ Download as JSON",
        data=json_bytes,
        file_name="cad_specification.json",
        mime="application/json",
        use_container_width=True,
    )
    d2.download_button(
        "⬇️ Download as CAD brief (.txt)",
        data=txt_bytes,
        file_name="cad_specification.txt",
        mime="text/plain",
        use_container_width=True,
    )

st.divider()
st.caption(
    "⚠️ AI-generated specifications are a starting point, not a substitute for engineering "
    "judgment. Verify dimensions, materials, and tolerances before using them in SolidWorks, "
    "AutoCAD, or any real design submission."
)
