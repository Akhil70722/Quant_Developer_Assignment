#!/usr/bin/env python
"""
Launcher script for the Quant Developer Assignment app.

This script starts both the Django backend and React frontend.
For development, run: python app.py
"""
import subprocess
import sys
import time
from pathlib import Path


def main():
    """Start Django backend and React frontend."""
    root = Path(__file__).parent
    
    print("=" * 60)
    print("Quant Analytics Dashboard - Starting Services")
    print("=" * 60)
    
    # Check if we're in the right directory
    manage_py = root / "backend" / "manage.py"
    if not manage_py.exists():
        print("Error: backend/manage.py not found. Are you in the project root?")
        sys.exit(1)
    
    # Start Django migrations
    print("\n[1/3] Running Django migrations...")
    subprocess.run([sys.executable, str(manage_py), "migrate", "--run-syncdb"], check=False, cwd=str(root / "backend"))
    
    # Start Django server in background
    print("\n[2/3] Starting Django backend server on http://localhost:8000...")
    django_process = subprocess.Popen(
        [sys.executable, str(manage_py), "runserver", "0.0.0.0:8000"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=str(root / "backend"),
    )
    
    # Wait a bit for Django to start
    time.sleep(3)
    
    # Check if frontend exists
    frontend_dir = root / "frontend"
    if not (frontend_dir / "package.json").exists():
        print("\n[3/3] Frontend not found. Please run 'cd frontend && npm install && npm start' manually.")
        print("\nDjango backend is running. Access API at http://localhost:8000")
        print("Press Ctrl+C to stop.")
        try:
            django_process.wait()
        except KeyboardInterrupt:
            django_process.terminate()
            print("\nStopped.")
        return
    
    # Start React frontend
    print("\n[3/3] Starting React frontend on http://localhost:3000...")
    print("Note: First time setup may take a few minutes to install npm packages.")
    print("\n" + "=" * 60)
    print("Services starting:")
    print("  - Django API: http://localhost:8000")
    print("  - React App: http://localhost:3000")
    print("=" * 60)
    print("\nPress Ctrl+C to stop all services.\n")
    
    try:
        # Start React (this will block)
        subprocess.run(
            ["npm", "start"],
            cwd=frontend_dir,
            check=True,
        )
    except KeyboardInterrupt:
        print("\n\nStopping services...")
        django_process.terminate()
        print("Stopped.")


if __name__ == "__main__":
    main()
