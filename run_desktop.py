#!/usr/bin/env python
"""
Desktop Application Launcher
Run this to start the PyQt6 desktop interface
"""

import sys
import os

# Add project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'shuttle_system.settings')

try:
    from desktop_app import main
    print("Starting Shuttle Allocation Desktop Application...")
    print("Make sure Django server is running for data access!")
    main()
except ImportError as e:
    print(f"Error: {e}")
    print("\nPlease install desktop requirements:")
    print("pip install -r requirements_desktop.txt")
    sys.exit(1)
except Exception as e:
    print(f"Application error: {e}")
    sys.exit(1)