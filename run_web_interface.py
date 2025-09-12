#!/usr/bin/env python
"""
RAG-Anything Web Interface Launcher
Checks dependencies and starts the web server
"""

import sys
import subprocess
import os
from pathlib import Path

def check_and_install_dependencies():
    """Check if required packages are installed and install if missing"""
    required_packages = [
        'flask',
        'flask-cors', 
        'werkzeug',
        'flask-socketio'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print(f"Installing missing packages: {', '.join(missing_packages)}")
        subprocess.check_call([
            sys.executable, '-m', 'pip', 'install'
        ] + missing_packages)
        print("✅ Dependencies installed successfully!")

def main():
    """Main launcher function"""
    print("🚀 RAG-Anything Web Interface Launcher")
    print("=" * 50)
    
    # Check if we're in the right directory
    if not os.path.exists('app.py'):
        print("❌ Error: app.py not found in current directory")
        print("Please run this script from the RAG-Anything root directory")
        sys.exit(1)
    
    # Check and install dependencies
    try:
        check_and_install_dependencies()
    except Exception as e:
        print(f"❌ Error installing dependencies: {e}")
        sys.exit(1)
    
    # Create necessary directories
    directories = ['uploads', 'rag_storage', 'output', 'templates']
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
    
    print("\n📁 Directory structure verified")
    print("🔑 Using OpenAI API key from app.py")
    print("🌐 Starting web server...")
    print("\n" + "=" * 50)
    
    # Start the Flask application
    try:
        from app import app
        print("✅ RAG-Anything Web Interface is running!")
        print("🌐 Open your browser and navigate to: http://localhost:5000")
        print("📝 Use Ctrl+C to stop the server")
        print("=" * 50)
        app.run(debug=True, host='0.0.0.0', port=5000)
    except KeyboardInterrupt:
        print("\n\n👋 Server stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
