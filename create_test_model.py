#!/usr/bin/env python3
"""
Create a simple ONNX model for testing
"""

import sys
from pathlib import Path

try:
    import onnx
    import numpy as np
except ImportError:
    print("Installing ONNX...")
    import subprocess
    subprocess.run([sys.executable, "-m", "pip", "install", "onnx", "-q"], check=True)
    import onnx
    import numpy as np

MODELS_DIR = Path(__file__).parent / "deepfake-backend" / "models"
TARGET_MODEL = MODELS_DIR / "deepfake.onnx"

def create_simple_model():
    """Create a simple ONNX model for image classification"""
    print("Creating a simple test ONNX model...")
    
    # Create input
    input_tensor = onnx.helper.make_tensor_value_info(
        'input', onnx.TensorProto.FLOAT, [1, 3, 224, 224]
    )
    
    # Create output  
    output_tensor = onnx.helper.make_tensor_value_info(
        'output', onnx.TensorProto.FLOAT, [1, 2]
    )
    
    # Create a simple flatten + gemm nodes
    flatten = onnx.helper.make_node(
        'Flatten',
        inputs=['input'],
        outputs=['flattened'],
        axis=1
    )
    
    # MatMul with weights
    weights = np.random.randn(150528, 2).astype(np.float32)
    weights_init = onnx.helper.make_tensor(
        name='weights',
        data_type=onnx.TensorProto.FLOAT,
        dims=[150528, 2],
        vals=weights.tobytes(),
        raw=True
    )
    
    gemm = onnx.helper.make_node(
        'MatMul',
        inputs=['flattened', 'weights'],
        outputs=['output']
    )
    
    # Create graph
    graph_def = onnx.helper.make_graph(
        [flatten, gemm],
        'SimpleClassifier',
        [input_tensor],
        [output_tensor],
        [weights_init]
    )
    
    # Create model
    model_def = onnx.helper.make_model(
        graph_def,
        producer_name='SimpleDeepfakeDetector',
        opset_imports=[onnx.helper.make_operatorsetid('', 10)]
    )

    # Keep the model IR version within the range supported by the installed onnxruntime.
    model_def.ir_version = 10
    
    # Check model
    onnx.checker.check_model(model_def)
    
    # Save model
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    onnx.save(model_def, str(TARGET_MODEL))
    
    print(f"✓ Model created: {TARGET_MODEL}")
    print(f"  File size: {TARGET_MODEL.stat().st_size / (1024*1024):.2f} MB")
    
    return True

if __name__ == "__main__":
    try:
        if create_simple_model():
            print("\n✓ SUCCESS! Test model is ready")
            print("\nNow restart Django:")
            print("  python manage.py runserver")
            sys.exit(0)
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
