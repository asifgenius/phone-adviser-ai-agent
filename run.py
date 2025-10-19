#!/usr/bin/env python3
"""
Samsung Phone Advisor - Main Entry Point
Simplified launcher for API server mode.
"""

import sys
import os
import subprocess

def main():
    if len(sys.argv) > 1 and sys.argv[1] == "api":
        # Start the FastAPI server
        try:
            print("🚀 Starting Samsung Phone Advisor API server...")
            print("📍 Visit http://localhost:8000/docs for interactive documentation")
            print("🛑 Press Ctrl+C to stop the server")
            
            subprocess.run([
                sys.executable, "-m", "uvicorn", 
                "app.main:app", 
                "--reload",
                "--host", "0.0.0.0",
                "--port", "8000"
            ], check=True)
            
        except KeyboardInterrupt:
            print("\n🛑 Server stopped by user")
        except subprocess.CalledProcessError as e:
            print(f"❌ Error starting server: {e}")
            sys.exit(1)
    else:
        print("Samsung Phone Advisor")
        print("\nUsage:")
        print("  python run.py api    # Start API server")
        print("\nAPI server will be available at http://localhost:8000")
        print("Interactive docs at http://localhost:8000/docs")

if __name__ == "__main__":
    main()