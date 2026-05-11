#!/usr/bin/env python3
"""
Download ONNX model from HuggingFace or direct URL
"""

import os
import sys
from pathlib import Path
import urllib.request
import zipfile

MODELS_DIR = Path(__file__).parent / "deepfake-backend" / "models"
TARGET_MODEL = MODELS_DIR / "deepfake.onnx"

# Direct download URLs for ONNX models
MODEL_URLS = [
    {
        "name": "MesoNet ONNX",
        "url": "https://github.com/kartikeya13/deepfake-detection-meso/raw/master/MesoNet_onnx.onnx",
        "filename": "deepfake.onnx"
    },
    {
        "name": "Lightweight Deepfake Detector",
        "url": "https://huggingface.co/dima806/deepfake_detector_onnx/resolve/main/deepfake_detector.onnx",
        "filename": "deepfake.onnx"
    }
]

def download_file(url, destination):
    """Download file with progress bar"""
    print(f"📥 Downloading from {url}")
    
    def show_progress(block_num, block_size, total_size):
        downloaded = block_num * block_size
        if total_size > 0:
            percent = min(100, int(100.0 * downloaded / total_size))
            print(f"  Progress: {percent}%", end='\r')
    
    try:
        urllib.request.urlretrieve(url, destination, show_progress)
        print(f"  Progress: 100%        ")
        return True
    except Exception as e:
        print(f"✗ Download failed: {e}")
        return False

def main():
    print("=" * 60)
    print("Deepfake Detection ONNX Model Downloader")
    print("=" * 60)
    
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    print(f"✓ Models directory: {MODELS_DIR}\n")
    
    for model_info in MODEL_URLS:
        print(f"Trying: {model_info['name']}")
        if download_file(model_info['url'], TARGET_MODEL):
            file_size = TARGET_MODEL.stat().st_size / (1024 * 1024)
            print(f"✓ SUCCESS!")
            print(f"\nModel saved to: {TARGET_MODEL}")
            print(f"File size: {file_size:.2f} MB")
            print("\nRestart Django to load the model:")
            print("  python manage.py runserver")
            return True
        print()
    
    print("=" * 60)
    print("✗ Could not download model from any source")
    print("=" * 60)
    return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
