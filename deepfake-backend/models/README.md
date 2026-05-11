# Model Folder

Place your trained ONNX deepfake model in this folder with the name:

- deepfake.onnx

Or set a custom path in `.env` using:

- DEEPFAKE_ONNX_MODEL_PATH

Current backend expects image classification style output:
- Single logit output, or
- Multi-class logits/probabilities where fake class index is configurable using DEEPFAKE_MODEL_FAKE_INDEX.
