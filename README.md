
# AI-Powered Invoice Processor

Upload an invoice image or PDF in the Streamlit app, or run the command-line
program. The app turns each invoice page into an image, asks the Gemini vision
model to read its fields, checks the response, and shows or saves validated
JSON.

The Streamlit app also keeps a local SQLite history. It skips exact file
duplicates before calling Gemini and flags invoices with a matching vendor and
invoice number after extraction. Search the history or review spending totals
grouped by vendor and currency. Arithmetic checks compare line-item sums,
subtotal, tax, and invoice total when those values are present; discrepancies
are flagged for human review and do not block processing. The database is
stored in the project folder; keep the machine and workspace secure because
invoice details are stored there.

Select multiple files to process a batch sequentially. Exact duplicates are
skipped, individual failures do not stop later files, and the batch report can
be downloaded as CSV alongside each available invoice JSON.

## How it works

```mermaid
flowchart TD
  subgraph APP["Streamlit batch workflow"]
    A["Select one or more invoice files"] --> B["Process files sequentially"]
    B --> C{"SHA-256 already in local history?"}
    C -->|Yes| D["Mark exact duplicate; skip model call"]
    C -->|No| E["Convert PDF pages to images"]
    E --> F["Gemini extracts invoice fields"]
    F --> G{"Pydantic schema valid?"}
    G -->|No| H["Record this file as failed"]
    G -->|Yes| I{"Vendor and invoice number already saved?"}
    I -->|Yes| J["Mark identity duplicate"]
    I -->|No| K["Audit line items, subtotal, tax, and total"]
    K --> L["Save invoice and audit status to local SQLite history"]
    D --> M["Show per-file results; export batch CSV and invoice JSON"]
    H --> M
    J --> M
    L --> M
    M --> N["Continue with next file"]
    L --> O["Search history and view spending by vendor/currency"]
  end

  subgraph CLI["Command-line workflow"]
    P["Provide one invoice file"] --> Q["Convert pages, extract, and validate"]
    Q -->|Valid| R["Print result and save JSON"]
    Q -->|Invalid or API error| S["Report processing error"]
  end
```

The Streamlit app processes selected files one at a time. Exact file duplicates
are caught before contacting Gemini; a matching vendor and invoice number is
checked after extraction. Valid invoices are arithmetically audited and saved
to local history, with discrepancies flagged for review rather than silently
rejected. A failure on one file does not stop the rest of the batch. The CLI
processes one file and saves validated JSON. PDFs can contain multiple pages,
which are sent together for extraction. Gemini processing requires an API key
and may incur provider charges.

## Screenshots

**Batch upload**

![Invoice Processor batch upload screen](docs/screenshots/streamlit-batch-upload.png)

**Interactive spending summary**

![Invoice Processor spending chart](docs/screenshots/streamlit-spending.png)

**Searchable invoice history**

![Invoice Processor invoice history](docs/screenshots/streamlit-history.png)

**Sample invoice used for testing**

![Sample invoice image](sample_invoices/sample_invoice.png)

## Project files, mapped to the architecture diagram

| File | Architecture stage |
|---|---|
| `main.py` | Orchestrates the whole pipeline — the file you run |
| `pdf_utils.py` | **Python Processing** — turns a PDF/image into page images |
| `config.py` | Loads your Gemini API key and model settings |
| `vision_extractor.py` | **Vision Model API** — gets structured fields from the page image(s) |
| `schemas.py` | The `Invoice` Pydantic schema — the **Structured Response** contract |
| `validator.py` | **Pydantic Validation** — checks the response against `schemas.py` |
| `batch_processor.py` | Processes multiple uploads, skips exact duplicates, and isolates per-file failures |
| `invoice_audit.py` | Checks invoice arithmetic and reports discrepancies for review |
| `invoice_store.py` | Stores invoices in SQLite and handles duplicate lookup, search, and summaries |
| `test_validation.py`, `test_invoice_*.py`, `test_batch_processor.py` | Validate schema, storage, audit, and batch behavior without API calls |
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

## API usage and cost

Each invoice run sends data to the configured Gemini API and may be billed
according to your Google AI plan and model pricing. Check the current provider
pricing before processing invoices. `test_validation.py` does not call the
API and can be run without spending API credit.
