# Quick Reference Guide (v0.0.4)

## Module Overview

### Core Modules

| Module | Purpose | Key Classes/Functions |
|--------|---------|----------------------|
| `app.py` | **[NEW]** Web Interface (Streamlit) | `st.set_page_config()`, `process_single_file()` |
| `database.py` | **[NEW]** SQL History & Stats | `init_db()`, `add_job()`, `get_stats()` |
| `pdf_processor.py` | Core Processing Logic | `PDFProcessingSystem`, `process_folder()` |
| `vlm_client.py` | LM Studio Client | `VLMClient` |
| `build.py` | **[NEW]** Executable Builder | `create_executable()` |

## Module Dependencies
```
app.py (Streamlit UI)
  ├── database.py       (SQLite Storage)
  └── pdf_processor.py  (Logic)
        ├── vlm_client.py
        └── pdf_extractor.py
```

## Quick Start (Web UI)

### 1. Run the Dashboard
```bash
streamlit run app.py
```
*   Opens in your browser at `http://localhost:8501`.
*   **Drag & Drop** PDFs to process them.
*   **View History** tab to see past jobs.

### 2. Connect Intelligence (VLM)
1.  Open **LM Studio** and start the server (default `http://localhost:1234/v1`).
2.  In the Dashboard Sidebar, check your settings.
3.  Select "vlm" method for complex layouts.

## Quick Start (Code)

### Example 1: Database Interaction
```python
import database as db

# Initialize DB (creates processing.db)
db.init_db()

# Log a new job
job_id = db.add_job(
    file_path="C:/docs/invoice.pdf",
    file_name="invoice.pdf",
    file_size=1024,
    status="pending",
    method="vlm"
)

# Update status
db.update_job_status(job_id, "done", processing_time_seconds=12.5)

# Get stats
stats = db.get_stats()
print(f"Total Success: {stats['completed']}")
```

### Example 2: Build Executable
To create a standalone `.exe` for sharing:
```bash
python build.py
```
*   Output will be in `dist/PDF_Processor.exe`.

## Configuration Reference (`config.json`)
Same as v0.0.3, but checks `api` section for token limits.
```json
{
  "api": {
    "max_tokens": 4096
  },
  "lm_studio": { ... }
}
```

## Database Schema (`processing.db`)
Table: `processing_jobs`
- `id`: Integer (PK)
- `file_path`: Text
- `status`: Text ('pending', 'processing', 'done', 'failed')
- `processing_time_seconds`: Real
- `created_at`: Datetime

## Troubleshooting
### "Streamlit not found"
*   **Fix**: `pip install streamlit altair pandas`

### "Database locked"
*   **Fix**: Ensure you don't have the `processing.db` file open in a viewer (like DB Browser) while the app is writing to it.

### "VLM Connection Failed" in UI
*   **Fix**: Verify LM Studio Server is ON and accessible at the URL in the sidebar.
