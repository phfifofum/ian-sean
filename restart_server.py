#!/usr/bin/env python3
"""
Restart Server Script
====================
Kill any process on port 8000 and start the FastAPI server
"""

import os
import subprocess
import sys
import time

def kill_port_8000():
    """Kill any process running on port 8000"""
    try:
        print("🔄 Checking for processes on port 8000...")
        
        # Get processes using port 8000
        result = subprocess.run(['lsof', '-ti:8000'], capture_output=True, text=True)
        
        if result.returncode == 0 and result.stdout.strip():
            pids = result.stdout.strip().split('\n')
            print(f"🎯 Found {len(pids)} process(es) on port 8000: {', '.join(pids)}")
            
            # Kill each process
            for pid in pids:
                if pid.strip():
                    try:
                        subprocess.run(['kill', '-9', pid.strip()], check=True)
                        print(f"✅ Killed process {pid}")
                    except subprocess.CalledProcessError:
                        print(f"⚠️ Could not kill process {pid} (may already be dead)")
            
            # Wait a moment for processes to die
            time.sleep(2)
            
        else:
            print("✅ No processes found on port 8000")
            
    except FileNotFoundError:
        print("⚠️ lsof command not found, skipping port check")
    except Exception as e:
        print(f"⚠️ Error killing port 8000: {e}")

def start_server():
    """Start the FastAPI server"""
    try:
        print("🚀 Starting FastAPI server...")
        print("📡 Server will be available at: http://localhost:8000")
        print("🏥 Health check: http://localhost:8000/health")
        print("📚 API docs: http://localhost:8000/docs")
        print("⏹️  Press CTRL+C to stop the server")
        print("-" * 60)
        
        # Start the server using src/main.py
        os.execv(sys.executable, [sys.executable, 'src/main.py'])
        
    except Exception as e:
        print(f"❌ Error starting server: {e}")
        sys.exit(1)

def main():
    print("🔄 RESTARTING FASTAPI SERVER ON PORT 8000")
    print("=" * 60)
    
    # Step 1: Kill port 8000
    kill_port_8000()
    
    # Step 2: Start server
    start_server()

if __name__ == "__main__":
    main()