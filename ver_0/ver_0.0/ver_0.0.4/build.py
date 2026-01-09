import PyInstaller.__main__
import streamlit
import os

def get_streamlit_path():
    return os.path.dirname(streamlit.__file__)

def build():
    print("Building executable...")
    
    streamlit_path = get_streamlit_path()
    print(f"Streamlit path: {streamlit_path}")

    PyInstaller.__main__.run([
        'run_app.py',
        '--name=PDF_Processor',
        '--onefile',
        '--clean',
        
        # Collect Streamlit static files
        f'--add-data={streamlit_path}/static;streamlit/static',
        f'--add-data={streamlit_path}/runtime;streamlit/runtime',
        
        # Include our app files
        '--add-data=app.py;.',
        '--add-data=config.json;.',
        '--add-data=constants.py;.',
        '--add-data=config_manager.py;.',
        '--add-data=pdf_processor.py;.',
        '--add-data=resource_checker.py;.',
        '--add-data=pdf_extractor.py;.',
        '--add-data=utils.py;.',
        '--add-data=vlm_client.py;.',
        '--add-data=database.py;.',
        '--add-data=exceptions.py;.',

        # Hidden imports often missed by PyInstaller
        '--hidden-import=streamlit',
        '--hidden-import=streamlit.web.cli',
        '--hidden-import=pandas',
        '--hidden-import=altair',
        '--hidden-import=PIL',
        '--hidden-import=PIL.Image',
        '--hidden-import=PyPDF2',
        '--hidden-import=fitz',
        '--hidden-import=requests',
        '--hidden-import=psutil',
        '--hidden-import=watchdog',
        
        # Copy metadata for streamlit (fixes PackageNotFoundError)
        '--copy-metadata=streamlit',
        
        # Windows specific (hide console if desired, but we keep it for logs for now)
        # '--noconsole',
    ])

    print("\nBuild Complete! Check the 'dist' folder.")

if __name__ == "__main__":
    build()
