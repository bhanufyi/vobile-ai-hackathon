"""
Main entry point for the College Football Photo Context Analyzer
"""

import os
import sys
from pathlib import Path

# Add src to Python path
sys.path.append(str(Path(__file__).parent / "src"))

# Set environment variables for development
os.environ.setdefault("STREAMLIT_SERVER_PORT", "8501")
os.environ.setdefault("STREAMLIT_SERVER_ADDRESS", "localhost")

if __name__ == "__main__":
    import streamlit.web.cli as stcli
    
    # Run Streamlit app
    sys.argv = [
        "streamlit", 
        "run", 
        str(Path(__file__).parent / "src" / "ui" / "streamlit_app.py"),
        "--server.port=8501",
        "--server.address=localhost"
    ]
    
    sys.exit(stcli.main())