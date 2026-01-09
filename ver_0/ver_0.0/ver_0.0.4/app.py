import streamlit as st
import pandas as pd
import altair as alt
import time
import os
import logging
from pathlib import Path
from datetime import datetime

# Import core modules
from pdf_processor import PDFProcessingSystem
from config_manager import ConfigManager
import database as db

# Setup logging for Streamlit
# We rely on the system's logging but ensure it doesn't clutter the UI unless requested
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page config
st.set_page_config(
    page_title="PDF Processor v0.0.4",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Constants
UPLOAD_DIR = Path("inputs")
OUTPUT_DIR = Path("output")
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# --- Session State Initialization ---
if 'config' not in st.session_state:
    st.session_state.config = ConfigManager()

# Self-healing: Ensure config supports API section (fix for stale session state)
try:
    st.session_state.config.get('api.max_tokens')
except Exception:
    logger.warning("Config missing api section, reloading...")
    st.session_state.config = ConfigManager()

if 'processor' not in st.session_state:
    # Initialize with config
    st.session_state.processor = PDFProcessingSystem(st.session_state.config)
    # Initialize DB
    db.init_db()

# --- Helper Functions ---
def save_uploaded_file(uploaded_file):
    file_path = UPLOAD_DIR / uploaded_file.name
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return file_path

def process_single_file(file_path: Path, method: str, vlm_url: str = None, enable_cleanup: bool = False, selected_model: str = None, max_tokens: int = 4096):
    """
    Process a single file using the shared processor instance.
    This mirrors the logic in main.py's main loop but for a single triggered event.
    """
    processor = st.session_state.processor
    
    # 1. Setup Processor for this run
    use_vlm = (method == "vlm")
    
    if use_vlm:
        if not vlm_url:
            return "failed", "VLM URL is required for VLM method."
            
        # Connect to VLM (if not already connected or URL changed)
        # Note: We trust the Sidebar 'Connect' to have popularized available models, 
        # but we ensure connection here just in case.
        if not processor.vlm_client or processor.vlm_client.base_url != vlm_url:
            with st.spinner("Connecting to VLM server..."):
                conn_result = processor.setup_vlm(vlm_url)
                if not conn_result:
                    return "failed", "Failed to connect to VLM server at " + vlm_url
        
        # Apply Model Selection & Token Limit
        if processor.vlm_client:
             if selected_model:
                 # Force the selected model by making it the only priority
                 processor.vlm_client.model_priority_list = [selected_model]
             
             # Apply user-defined max tokens
             processor.vlm_client.max_tokens = max_tokens
    
    # Setup extractor (updates DPI, VLM client ref, etc.)
    processor.setup_extractor(use_vlm=use_vlm)

    # 2. Add Job to DB
    file_name = file_path.name
    file_size = file_path.stat().st_size
    job_id = db.add_job(
        str(file_path), 
        file_name, 
        file_size, 
        status="processing",
        method=method
    )

    start_time = time.time()
    
    try:
        # 3. Process
        name, text = processor.process_single_pdf(
            file_path, 
            method=method, 
            enable_cleanup=enable_cleanup
        )
        
        duration = time.time() - start_time
        
        # Check for error constants
        if text in ["ERROR", "STOPPED", "NO_TEXT"]:
             db.update_job_status(job_id, "failed", processing_time_seconds=duration)
             return "failed", f"Processing returned status: {text}"

        # 4. Save Result (Text)
        output_file = OUTPUT_DIR / f"{file_path.stem}.txt"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(text)
            
        # 5. Update DB
        db.update_job_status(job_id, "done", processing_time_seconds=duration)
        
        return "done", text
        
    except Exception as e:
        duration = time.time() - start_time
        db.update_job_status(
            job_id, 
            "failed", 
            error_message=str(e),
            processing_time_seconds=duration
        )
        return "failed", str(e)


# --- Sidebar UI ---
st.sidebar.title("⚙️ Operations")

# Stats
st.sidebar.subheader("System Status")
try:
    stats = db.get_stats()
    st.sidebar.metric("Total Jobs", stats['total_jobs'])
    col_a, col_b = st.sidebar.columns(2)
    col_a.metric("Completed", stats['completed'])
    col_b.metric("Failed", stats['failed'], delta_color="inverse")
except Exception:
    st.sidebar.text("Stats unavailable")

st.sidebar.markdown("---")

# Configuration
st.sidebar.subheader("Configuration")
method = st.sidebar.selectbox(
    "Extraction Method",
    ["traditional", "vlm"],
    help="'traditional' uses PyMuPDF (fast). 'vlm' uses Visual Language Models (slower, better for creative layouts)."
)

# AI Cleanup Option (Always visible)
enable_cleanup = st.sidebar.checkbox(
    "Enable AI Cleanup", 
    value=False, 
    help="Use VLM/LLM to clean up and format the extracted text (fixes typos, broken paragraphs)."
)

vlm_url = None
selected_model = None
user_max_tokens = 4096

# Show VLM settings if method is VLM OR cleanup is enabled
show_vlm_settings = (method == "vlm") or enable_cleanup

if show_vlm_settings:
    if method == "traditional" and enable_cleanup:
        st.sidebar.info("💡 cleanup requires VLM connection")

    # Get default from config in session state
    default_url = st.session_state.config.get('lm_studio.base_url')
    vlm_url = st.sidebar.text_input("VLM Server URL", value=default_url)
    
    # Initialize available models in session state if needed
    if 'vlm_models' not in st.session_state:
        st.session_state.vlm_models = []
    
    # Connect Button
    if st.sidebar.button("Connect & Fetch Models"):
        processor = st.session_state.processor
        with st.spinner("Connecting..."):
            # Update max_tokens from config first to respect defaults
            processor.config.set('api.max_tokens', user_max_tokens)
            if processor.setup_vlm(vlm_url):
                models = processor.vlm_client.get_available_models()
                st.session_state.vlm_models = models
                if models:
                    st.sidebar.success(f"Found {len(models)} models")
                else:
                    st.sidebar.warning("Connected, but no models found.")
            else:
                st.sidebar.error("Connection Failed")
                st.session_state.vlm_models = []

    # Model Selection Dropdown
    if st.session_state.vlm_models:
        selected_model = st.sidebar.selectbox("Select VLM Model", st.session_state.vlm_models)
        
    # Max Tokens Input
    default_max_tokens = st.session_state.config.get('api.max_tokens')
    user_max_tokens = st.sidebar.number_input(
        "Max Output Tokens", 
        min_value=128, 
        max_value=32768, 
        value=default_max_tokens, 
        step=256,
        help="Increase this if output is truncated (e.g. references missing)."
    )

# --- Main Content ---
st.title("📄 PDF Processing Dashboard")

tab1, tab2, tab3 = st.tabs(["📤 Upload & Process", "📊 History & Metrics", "📚 Documentation"])

with tab1:
    st.header("Process Documents")
    
    # Input Source Selection
    input_source = st.radio("Input Source", ["Upload Files", "Local Folder"], horizontal=True)
    
    files_to_process = []
    
    if input_source == "Upload Files":
        uploaded_files = st.file_uploader("Choose PDF files", type="pdf", accept_multiple_files=True)
        if uploaded_files:
            st.info(f"{len(uploaded_files)} files selected.")
            files_to_process = uploaded_files
            
    else:  # Local Folder
        folder_path = st.text_input("Enter local folder path", help="Absolute path to folder containing PDFs")
        if folder_path:
            p = Path(folder_path)
            if p.exists() and p.is_dir():
                pdf_files = list(p.glob("*.pdf"))
                st.info(f"Found {len(pdf_files)} PDF files in folder.")
                files_to_process = pdf_files
            else:
                st.error("Invalid folder path.")

    # Display settings summary
    settings_text = f"**Settings:** Method=`{method}`"
    if method == "vlm":
        settings_text += f", Model=`{selected_model or 'Auto'}`, Tokens=`{user_max_tokens}`, Cleanup=`{enable_cleanup}`"
    st.markdown(settings_text)
    
    if st.button("Start Processing", type="primary", disabled=not files_to_process):
        
        # UI Elements for progress
        progress_bar = st.progress(0)
        status_text = st.empty()
        results_container = st.container()
        
        total_files = len(files_to_process)
        processed_count = 0
        success_count = 0
        
        # Loop through files
        for i, item in enumerate(files_to_process):
            
            # Handle UploadedFile vs Path
            if input_source == "Upload Files":
                file_path = save_uploaded_file(item) # Helper saves to inputs/
                display_name = item.name
            else:
                file_path = item
                display_name = item.name
                
            status_text.text(f"Processing ({i+1}/{total_files}): {display_name}...")
            
            # Process
            # We reuse process_single_file which handles DB logging and everything
            status, result = process_single_file(
                file_path, 
                method, 
                vlm_url, 
                enable_cleanup, 
                selected_model, 
                user_max_tokens
            )
            
            processed_count += 1
            progress_bar.progress(processed_count / total_files)
            
            if status == "done":
                success_count += 1
                with results_container.expander(f"✅ {display_name}", expanded=False):
                    st.text_area(f"Result: {display_name}", value=result, height=200)
            else:
                with results_container.expander(f"❌ {display_name}", expanded=True):
                    st.error(f"Failed: {result}")
        
        status_text.text(f"Completed! ({success_count}/{total_files} successful)")
        if success_count == total_files:
            st.success("All files processed successfully!")
        else:
            st.warning(f"Processing finished with {total_files - success_count} errors.")


with tab2:
    st.header("Processing History")
    if st.button("Refresh Data"):
        st.rerun()
    
    try:
        df = db.get_jobs(limit=100)
        if not df.empty:
            st.dataframe(
                df[['id', 'file_name', 'status', 'method', 'processing_time_seconds', 'created_at']],
                use_container_width=True,
                hide_index=True
            )
            
            st.subheader("Analytics")
            c1, c2 = st.columns(2)
            with c1:
                chart_status = alt.Chart(df).mark_arc().encode(
                    theta='count()', color='status'
                ).properties(title="Job Status")
                st.altair_chart(chart_status, use_container_width=True)
            with c2:
                # Basic timeline
                chart_time = alt.Chart(df).mark_point().encode(
                    x='created_at', y='processing_time_seconds', color='method', tooltip=['file_name', 'processing_time_seconds']
                ).properties(title="Processing Duration")
                st.altair_chart(chart_time, use_container_width=True)
        else:
            st.info("No history yet.")
    except Exception as e:
        st.error(f"Could not load history: {e}")

with tab3:
    st.markdown("## Guide")
    st.markdown("""
    ### How to use
    1. **Upload**: Drag and drop a PDF file.
    2. **Configure**: Choose 'traditional' for speed, or 'vlm' for complex layouts.
       - If 'vlm', ensure your LM Studio server is running and the URL is correct.
    3. **Process**: Click Start.
    
    ### Troubleshooting
    - **Connection Failed**: Check if LM Studio is running.
    - **Empty Output**: Try a different method.
    """)

