# PDF Processing System v0.0.4 - Observability & Scale

This version introduces a Web Dashboard and Database Integration to the PDF Processing System.

## Features
- **Web Dashboard**: Built with Streamlit for easy interaction.
- **VLM Model Selection**: Dynamically fetch and select available models from LM Studio.
- **Hybrid Extraction**: Combine fast Traditional extraction with AI-powered Cleanup.
- **Batch Processing**:
    - **Multi-File Upload**: Process multiple PDFs at once.
    - **Local Folder Mode**: Process entire directories directly.
- **Configurable Intelligence**: Adjust token limits and toggles for AI cleanup.
- **Database Tracking**: Stores job history in SQLite (`processing.db`).
- **Visual Analytics**: Interactive charts for success rates and processing times.

## Setup

1.  **Install Requirements**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Run the Dashboard**:
    ```bash
    streamlit run app.py
    ```

## Usage
- **Process Documents**:
    - Choose "Upload Files" or "Local Folder".
    - Select Extraction Method:
        - **Traditional**: Fast, standard text extraction.
        - **VLM**: Slow, precise, AI-powered extraction (requires LM Studio).
    - **(Optional) AI Cleanup**: Check "Enable AI Cleanup" to use LLM for formatting text after extraction.
- **History**: View past jobs and performance metrics in the second tab.

## Configuration
- **Sidebar Settings**:
    - **Max Output Tokens**: Adjust max tokens (up to 32k) to prevent truncation.
    - **VLM Server URL**: Point to your local or remote LM Studio instance.
- **File Settings**:
    - `config.json`: Permanent backend settings.

## Building the Executable (Standalone)

You can create a standalone `.exe` (Windows) or binary (Mac/Linux) to run the app without installing Python.

1.  **Install PyInstaller**:
    ```bash
    pip install pyinstaller
    ```

2.  **Run Build Script**:
    ```bash
    python build.py
    ```

3.  **Run App**:
    - Go to the `dist/` folder.
    - Run `PDF_Processor.exe` (or `PDF_Processor` on Mac/Linux).
    - The server will start and automatically open your default browser.

