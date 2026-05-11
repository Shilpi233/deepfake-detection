#!/usr/bin/env python3
"""
Kaggle Credentials Setup Script
"""

import json
import os
from pathlib import Path

def setup_kaggle_credentials():
    print("=" * 60)
    print("Kaggle Credentials Setup")
    print("=" * 60)
    
    username = input("\nEnter your Kaggle username: ").strip()
    api_key = input("Enter your Kaggle API key: ").strip()
    
    if not username or not api_key:
        print("✗ Username and API key cannot be empty")
        return False
    
    # Create .kaggle directory
    kaggle_dir = Path.home() / ".kaggle"
    kaggle_dir.mkdir(exist_ok=True)
    
    # Create kaggle.json
    kaggle_json = kaggle_dir / "kaggle.json"
    credentials = {
        "username": username,
        "key": api_key
    }
    
    with open(kaggle_json, 'w') as f:
        json.dump(credentials, f)
    
    # Set permissions (Windows: no need, Unix: chmod 600)
    if os.name != 'nt':
        os.chmod(kaggle_json, 0o600)
    
    print(f"\n✓ Kaggle credentials saved to {kaggle_json}")
    print(f"✓ Username: {username}")
    print("\nNow run the download script again:")
    print("  python download_model.py")
    return True

if __name__ == "__main__":
    setup_kaggle_credentials()
