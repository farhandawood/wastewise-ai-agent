# WasteWise AI Agent

**Identify Waste. Discover Better Choices. Reduce Environmental Impact.**

Built for **Green Shift Hacks 2026**, **WasteWise AI Agent** is a lightweight, AI-powered waste identification and sustainability decision-support web application.

Instead of stopping at object recognition, it guides users through the **Reuse → Repair → Recycle → Safe Disposal** hierarchy with practical, safety-aware instructions and tracks user-confirmed environmental impact using SQLite.

---

## Problem Statement

Many households throw away reusable, repairable, or recyclable items—or contaminate recycling bins—simply because they lack clear, practical guidance at the moment of disposal.

- Is a plastic bottle clean and safe to reuse, or should it be recycled?
- Should a broken phone be repaired, or taken to an authorized e-waste collection center?
- Can greasy cardboard be recycled?
- How should broken glass be contained safely?

## Solution

WasteWise AI Agent turns everyday waste confusion into concrete environmental action.

1. **Dual Input:** Upload a photograph (`JPG`, `JPEG`, `PNG`, `WEBP`) or enter a text description, with an optional city or region.
2. **AI Waste Identification:** Identifies the object, likely materials, waste category, observable condition, and confidence level. Uncertain identifications are flagged instead of guessed.
3. **Sustainability Decision Engine:** Evaluates **Reuse → Repair → Recycle → Safe Disposal** and applies safety guardrails, including battery and e-waste precautions, broken-glass containment, and contaminated-cardboard separation.
4. **Actionable Guidance:** Provides practical instructions, preparation steps, safety precautions, alternatives, and actions to avoid.
5. **User-Confirmed Impact Tracking:** Recommendations are never automatically counted. Users confirm what they actually did and enter the item's weight in kilograms. Confirmed activities are stored locally in SQLite and visualized in the **My Impact** dashboard.

---

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.12 |
| UI Framework | Streamlit |
| Vision & Text AI | Google Gemini (`google-genai`) |
| Additional AI Provider | OpenAI-compatible API (`openai`), if configured and supported |
| Image Processing | Pillow |
| Database | SQLite |
| Visualization | Plotly |
| Configuration | `python-dotenv` |

---

## Project Architecture

```text
User Input (Image or Text + Optional Location)
   │
   ▼
Image Validation (in-memory) / Text Check
   │
   ▼
AI Waste Identification (Structured JSON + Retry)
   │
   └──► Optional Demo / Offline Rule-Based Mode (text only)
   │
   ▼
Sustainability Decision Engine & Safety Guardrails
   │
   ▼
Practical Instructions + Reasoning + Local Guidance
   │
   ▼
User Action Confirmation
(Reuse / Repair / Recycle / Safe Disposal + Weight)
   │
   ▼
SQLite Persistence (data/wastewise.db)
   │
   ▼
My Impact Dashboard (Plotly)
```

### Directory Layout

```text
wastewise-agent/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── DEVPOST_SUBMISSION.md
├── modules/
│   ├── ai_agent.py
│   ├── decision_engine.py
│   ├── database.py
│   ├── environmental_impact.py
│   ├── image_analysis.py
│   └── schemas.py
├── components/
│   ├── waste_input.py
│   ├── results.py
│   ├── dashboard.py
│   └── about.py
├── assets/
│   └── logo.png
├── data/
│   └── .gitkeep
└── tests/
    └── test_core.py
```

---

## Environmental Impact Methodology

WasteWise AI Agent prioritizes honesty and transparency over inflated environmental claims.

- **Confirmed Activity Only:** Only actions explicitly confirmed by users are included in the impact dashboard. Analysis queries are tracked separately from completed actions.
- **Estimated Waste Diverted:** Calculated as:

  `Confirmed Reused Weight + Confirmed Recycled Weight`

  This is an estimate because actual municipal recycling recovery rates vary.
- **Separate Tracking for Repair & Safe Disposal:** Repaired weight is tracked separately to represent extended product life. Safely disposed weight is tracked separately to reflect responsible handling of hazardous or unsuitable waste.
- **No Fabricated Claims:** The application does not invent CO₂ emissions saved, trees saved, or water savings without documented environmental conversion factors.

---

## Installation & Setup

### 1. Clone or open the repository

Once the project is published on GitHub:

```bash
git clone YOUR_REPOSITORY_URL
cd wastewise-agent
```

Alternatively, open the existing project directory.

### 2. Create and activate a virtual environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API credentials

Copy `.env.example` to `.env` and configure your AI provider.

Example Gemini configuration:

```env
LLM_PROVIDER=auto
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

Never commit your `.env` file or expose API credentials publicly.

You can also configure a session-only API key through the application's sidebar settings.

### 5. Run the application

```bash
streamlit run app.py
```

Open the local URL displayed in your terminal, usually:

```text
http://localhost:8501
```

### 6. Run automated tests

```bash
pytest -v
```

---

## Example Test Cases

Try analyzing these items in the application:

| Waste Item | Expected Guidance |
|---|---|
| Empty plastic water bottle | Assess whether reuse is appropriate or recycling is preferable, with cleaning and cap guidance. |
| Broken mobile phone | Recommend certified e-waste recycling where appropriate, with battery safety and personal-data precautions. |
| Greasy pizza box | Separate soiled sections from clean cardboard and follow local disposal guidance. |
| Aluminum can | Recommend recycling after emptying and rinsing. |
| Old cotton clothes | Consider reuse, donation, repair, or suitable textile collection. |
| Food leftovers | Assess safe consumption if fresh or suitable composting/organic collection. |
| Broken glass jar | Recommend safe disposal with rigid-container protection. |
| Damaged wooden chair | Consider repair or suitable wood recovery; avoid burning treated or coated wood. |

*Recommendations may vary depending on the item's condition, material, contamination, and local disposal rules.*

---

## Known Limitations

- A single photograph cannot reliably reveal hidden materials, internal battery swelling, or invisible chemical contamination.
- Municipal recycling rules and collection facilities vary by location. WasteWise AI Agent provides cautious general guidance rather than claiming unverified local facility information.
- Material weights are self-reported by users.
- AI identification and recommendations may occasionally be inaccurate. Users should verify important safety and disposal guidance.

---

## Future Improvements

- Integration with verified municipal recycling directories.
- Multilingual support for broader community adoption.
- Exportable personal environmental impact summaries (CSV).

---

## Project Mission

**WasteWise AI Agent makes responsible waste decisions easier by helping people identify waste, discover better choices, and take practical environmental action.**

Small actions. Better choices. A cleaner future.
