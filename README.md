
# AI-Powered Invoice Processing Workflow

A working implementation of the architecture from the presentation:

```
Invoice (PDF/image) -> Python Processing -> Vision Model API
    -> Structured Response (JSON) -> Pydantic Validation -> Final Output
```

It sends an invoice image or PDF to Gemini's vision model, forces a
structured JSON answer out of it, then validates that answer against a
Pydantic schema before it's considered trustworthy.

## Project files, mapped to the architecture diagram

| File | Architecture stage |
|---|---|
| `main.py` | Orchestrates the whole pipeline — the file you run |
| `pdf_utils.py` | **Python Processing** — turns a PDF/image into page images |
| `config.py` | Loads your Gemini API key and model settings |
| `vision_extractor.py` | **Vision Model API** — gets structured fields from the page image(s) |
| `schemas.py` | The `Invoice` Pydantic schema — the **Structured Response** contract |
| `validator.py` | **Pydantic Validation** — checks the response against `schemas.py` |
| `test_validation.py` | Proves the validation layer works, no API key needed |
| `example_output.json` | What a validated result looks like |
| `sample_invoices/sample_invoice.png` | A test invoice you can run immediately |

---

## Setup in VS Code on Windows

### 1. Install Python
Download Python 3.11+ from **python.org/downloads**. Run the installer and
**tick "Add python.exe to PATH"** before clicking Install — this is the step
people most often miss. Confirm it worked in Command Prompt:
```
python --version
```

### 2. Install VS Code + the Python extension
Install VS Code from **code.visualstudio.com**, then in VS Code open
Extensions (`Ctrl+Shift+X`), search **Python** (publisher: Microsoft), and
install it.

### 3. Open the project
Unzip the project folder somewhere like `C:\Users\<you>\Documents\invoice-processor`,
then in VS Code: **File → Open Folder…** and select it.

### 4. Create and activate a virtual environment
Open a terminal in VS Code (`` Ctrl+` ``), then:
```powershell
python -m venv venv
venv\Scripts\activate
```
If PowerShell refuses with an execution-policy error, run this once and
activate again:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```
You'll know it worked when the prompt starts with `(venv)`.

### 5. Point VS Code at the virtual environment
`Ctrl+Shift+P` → **Python: Select Interpreter** → pick the one that shows
`.\venv\Scripts\python.exe`.

### 6. Install dependencies
```powershell
pip install -r requirements.txt
```

### 7. Add your API key
Get a key in Google AI Studio, copy `.env.example` to a new file named
`.env`, and paste it in:
```
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-3.5-flash-lite
```

### 8. Try the validation layer first (no API key spent)
```powershell
python test_validation.py
```
You should see one accepted invoice and two rejected ones, each with the
exact field Pydantic complained about.

### 9. Run the full pipeline
```powershell
python main.py sample_invoices\sample_invoice.png
```
This calls the real API, so it does spend a small amount of credit. It
prints the three pipeline stages as they run, then the validated JSON, and
saves it next to the input file as `sample_invoice.json`.

To use your own invoice, drop a PDF or image into `sample_invoices\` and
point the same command at it.

### Run the Streamlit demo
```powershell
streamlit run streamlit_app.py
```
Open the local URL printed in the terminal, upload an invoice, and select
**Process invoice**. The app displays validated results and lets you download
them as JSON.

---

## Why the validation step is the point

`schemas.py` marks `invoice_number`, `vendor_name`, and `total_amount` as
required. If the vision model can't read one of those off a blurry scan or
an unfamiliar layout, `validator.py` raises a `pydantic.ValidationError`
naming the exact missing or malformed field, instead of letting incomplete
data flow silently into a report or a database. `test_validation.py`
demonstrates exactly this without needing the API at all.

## How the extraction is actually forced into JSON

`vision_extractor.py` sends Gemini the Pydantic schema as a response schema
and requests `application/json` output. Gemini has to fill that structure,
so what comes back is already structured — Pydantic then double-checks it
rather than being the only thing standing between free text and your database.

## Extending this project

- **Swap the Vision Model API**: everything provider-specific lives in
  `config.py` and `vision_extractor.py`. Replace those two files for
  OpenAI/Gemini and the schema, validation, and CLI stay unchanged.
- **Batch processing**: loop over `Path("sample_invoices").glob("*.pdf")`
  and call `process_invoice()` from `main.py` for each file.
- **A database instead of a JSON file**: replace the `out_path.write_text(...)`
  line in `main.py` with an insert into whatever database you're using.
- **Multi-page invoices**: already handled — `pdf_utils.py` sends every page
  of a PDF to the model in one request.

## A note on cost

Each run is a real, billed API call (a few cents at most at Haiku pricing
for a typical invoice). `test_validation.py` is free — use it to check your
schema logic before you start spending credit on `main.py`.
