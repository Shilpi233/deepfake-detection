#!/usr/bin/env python3
"""
Deepfake Detection ONNX Model Downloader
Downloads model from Kaggle and places it in the correct directory
"""

import os
import sys
import subprocess
import zipfile
import shutil
from pathlib import Path

# Configuration
MODELS_DIR = Path(__file__).parent / "deepfake-backend" / "models"
TARGET_MODEL = MODELS_DIR / "deepfake.onnx"

# Kaggle datasets to try (in order of preference)
KAGGLE_DATASETS = [
    "rdeepak2002/deepfake-face-forensics",  # Best accuracy
    "niksingh619/deepfake-detection-meso",  # Lightweight
    "c0d3kx/deepfake-detection-onnx",      # Direct ONNX models
]

def setup_kaggle():
    """Check if Kaggle CLI is installed"""
    try:
        subprocess.run(["kaggle", "--version"], capture_output=True, check=True)
        print("✓ Kaggle CLI is installed")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("✗ Kaggle CLI not found. Installing...")
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "kaggle", "-q"],
                check=True
            )
            print("✓ Kaggle CLI installed")
            return True
        except subprocess.CalledProcessError:
            print("✗ Failed to install Kaggle CLI")
            return False

def verify_kaggle_credentials():
    """Check if Kaggle credentials exist"""
    kaggle_json = Path.home() / ".kaggle" / "kaggle.json"
    if kaggle_json.exists():
        print(f"✓ Kaggle credentials found at {kaggle_json}")
        return True
    else:
        print(f"✗ Kaggle credentials not found at {kaggle_json}")
        print("  Please download kaggle.json from https://www.kaggle.com/settings/account")
        print("  and place it at:", kaggle_json)
        return False

def create_models_dir():
    """Create models directory if it doesn't exist"""
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    print(f"✓ Models directory ready: {MODELS_DIR}")

def download_dataset(dataset_name):
    """Download dataset from Kaggle"""
    download_dir = MODELS_DIR / "temp_download"
    download_dir.mkdir(exist_ok=True)
    
    print(f"\n📥 Downloading from Kaggle: {dataset_name}")
    try:
        subprocess.run(
            ["kaggle", "datasets", "download", "-d", dataset_name, "-p", str(download_dir)],
            check=True,
            capture_output=True
        )
        print(f"✓ Download complete")
        return download_dir
    except subprocess.CalledProcessError as e:
        print(f"✗ Download failed: {e}")
        return None

def extract_zip(zip_path, extract_to):
    """Extract zip file"""
    print(f"📦 Extracting {zip_path.name}...")
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extract_to)
        print("✓ Extraction complete")
        return True
    except Exception as e:
        print(f"✗ Extraction failed: {e}")
        return False

def find_onnx_model(directory):
    """Recursively find .onnx file in directory"""
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith('.onnx'):
                return Path(root) / file
    return None

def cleanup(directory):
    """Remove temporary download directory"""
    if directory.exists():
        shutil.rmtree(directory)
        print("✓ Cleanup complete")

def main():
    print("=" * 60)
    print("Deepfake Detection ONNX Model Downloader")
    print("=" * 60)
    
    # Step 1: Setup
    if not setup_kaggle():
        return False
    
    if not verify_kaggle_credentials():
        return False
    
    create_models_dir()
    
    # Step 2: Try to download from each dataset
    for dataset in KAGGLE_DATASETS:
        download_dir = download_dataset(dataset)
        if not download_dir:
            continue
        
        # Find zip file
        zip_files = list(download_dir.glob("*.zip"))
        if zip_files:
            zip_path = zip_files[0]
            if extract_zip(zip_path, download_dir):
                # Find ONNX model
                onnx_path = find_onnx_model(download_dir)
                if onnx_path:
                    print(f"\n✓ Found ONNX model: {onnx_path.name}")
                    
                    # Copy to target location
                    shutil.copy2(onnx_path, TARGET_MODEL)
                    print(f"✓ Copied to: {TARGET_MODEL}")
                    
                    # Cleanup
                    cleanup(download_dir)
                    
                    print("\n" + "=" * 60)
                    print("✓ SUCCESS! Model is ready to use")
                    print("=" * 60)
                    print(f"\nModel location: {TARGET_MODEL}")
                    print(f"File size: {TARGET_MODEL.stat().st_size / (1024*1024):.2f} MB")
                    print("\nRestart your Django server to load the model:")
                    print("  python manage.py runserver")
                    return True
        
        # Cleanup before trying next dataset
        cleanup(download_dir)
    
    print("\n" + "=" * 60)
    print("✗ FAILED: Could not download any model")
    print("=" * 60)
    return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
