#!/usr/bin/env python3
"""
Samudhraa AI - Oceanographic Intelligence Platform
Startup script for the web application
"""

from importlib import import_module
import sys
from pathlib import Path

def main():
    """Start the Samudhraa AI web application"""
    
    print("🌊 Starting Samudhraa AI - Oceanographic Intelligence Platform")
    print("=" * 60)
    
    # Check if static directory exists
    static_dir = Path("static")
    if not static_dir.exists():
        print("❌ Static directory not found!")
        print("   Please ensure the 'static' directory exists with index.html")
        sys.exit(1)
    
    # Check if index.html exists
    index_file = static_dir / "index.html"
    if not index_file.exists():
        print("❌ index.html not found in static directory!")
        sys.exit(1)
    
    print("✅ Static files found")
    print("✅ Backend ready")
    print("✅ Starting web server...")
    print()
    print("🚀 Samudhraa AI is now running!")
    print("📱 Open your browser and go to: http://localhost:8000")
    print("🔗 API documentation: http://localhost:8000/docs")
    print()
    print("Press Ctrl+C to stop the server")
    print("=" * 60)
    
    # Import uvicorn lazily so startup prints a clear install hint.
    try:
        uvicorn = import_module("uvicorn")
    except ModuleNotFoundError:
        print("❌ Missing dependency: uvicorn")
        print("   Install with: py -3 -m pip install -r requirements.txt")
        sys.exit(1)

    # Start the server
    uvicorn.run(
        "backend:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )

if __name__ == "__main__":
    main()
