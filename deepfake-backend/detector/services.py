import io
import os
import tempfile
from pathlib import Path
from typing import Dict, Optional, Tuple

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

_MODEL: Optional[ort.InferenceSession] = None
_MODEL_ERROR: str = ""


def _model_path() -> Path:
    custom = os.getenv("DEEPFAKE_ONNX_MODEL_PATH", "").strip()
    if custom:
        return Path(custom)
    return Path(__file__).resolve().parents[1] / "models" / "deepfake.onnx"


def _test_model_marker_path() -> Path:
    return _model_path().with_suffix(".test-model")


def _model_input_size() -> int:
    return int(os.getenv("DEEPFAKE_MODEL_INPUT_SIZE", "224"))


def _decision_threshold() -> float:
    value = float(os.getenv("DEEPFAKE_DECISION_THRESHOLD", "0.45"))
    return float(min(max(value, 0.0), 1.0))


def _fake_class_index() -> int:
    return int(os.getenv("DEEPFAKE_MODEL_FAKE_INDEX", "1"))


def _parse_triplet(name: str, default: Tuple[float, float, float]) -> Tuple[float, float, float]:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if len(parts) != 3:
        return default
    try:
        return float(parts[0]), float(parts[1]), float(parts[2])
    except ValueError:
        return default


def _model_mean() -> Tuple[float, float, float]:
    return _parse_triplet("DEEPFAKE_MODEL_MEAN", (0.485, 0.456, 0.406))


def _model_std() -> Tuple[float, float, float]:
    return _parse_triplet("DEEPFAKE_MODEL_STD", (0.229, 0.224, 0.225))


def _model_layout(shape) -> str:
    forced = os.getenv("DEEPFAKE_MODEL_LAYOUT", "").strip().upper()
    if forced in {"NCHW", "NHWC"}:
        return forced

    if isinstance(shape, (list, tuple)) and len(shape) == 4:
        second = shape[1]
        last = shape[3]
        if second == 3:
            return "NCHW"
        if last == 3:
            return "NHWC"

    return "NCHW"


def _is_model_compatible(session: ort.InferenceSession) -> bool:
    input_meta = session.get_inputs()[0]
    shape = input_meta.shape

    if not isinstance(shape, (list, tuple)) or len(shape) != 4:
        return False

    layout = _model_layout(shape)
    channel_dim = shape[1] if layout == "NCHW" else shape[3]

    if channel_dim in (None, "None", "?"):
        return True

    try:
        return int(channel_dim) == 3
    except Exception:
        # Symbolic channel dimensions like 'num_channels' are valid for many ONNX exports.
        return True


def _byte_entropy(file_bytes: bytes) -> float:
    if not file_bytes:
        return 0.0
    counts = np.bincount(np.frombuffer(file_bytes, dtype=np.uint8), minlength=256)
    probabilities = counts[counts > 0] / len(file_bytes)
    entropy_bits = -np.sum(probabilities * np.log2(probabilities))
    return float(entropy_bits / 8.0)


def _load_model() -> Optional[ort.InferenceSession]:
    global _MODEL, _MODEL_ERROR

    if _MODEL is not None:
        return _MODEL

    model_file = _model_path()
    if not model_file.exists():
        _MODEL_ERROR = f"Model file not found: {model_file}"
        return None

    try:
        providers = ["CPUExecutionProvider"]
        session = ort.InferenceSession(str(model_file), providers=providers)

        if _test_model_marker_path().exists():
            _MODEL_ERROR = (
                "Synthetic test ONNX model detected. Falling back to heuristic scoring "
                "until a trained deepfake model is provided."
            )
            _MODEL = None
            return None

        if not _is_model_compatible(session):
            _MODEL_ERROR = (
                "Loaded ONNX model is incompatible with image/video classifier pipeline. "
                "Expected 4D tensor input with 3 channels."
            )
            _MODEL = None
            return None

        _MODEL = session
        _MODEL_ERROR = ""
        return _MODEL
    except Exception as exc:
        _MODEL_ERROR = str(exc)
        _MODEL = None
        return None


def _preprocess_image(image: Image.Image) -> np.ndarray:
    session = _load_model()
    size = _model_input_size()
    if session is None:
        image = image.convert("RGB").resize((size, size), Image.Resampling.BILINEAR)
        arr = np.asarray(image, dtype=np.float32) / 255.0
        arr = np.transpose(arr, (2, 0, 1))
        arr = np.expand_dims(arr, axis=0)
        return arr

    layout = _model_layout(session.get_inputs()[0].shape)
    image = image.convert("RGB").resize((size, size), Image.Resampling.BILINEAR)
    arr = np.asarray(image, dtype=np.float32) / 255.0
    mean = np.asarray(_model_mean(), dtype=np.float32).reshape((1, 1, 3))
    std = np.asarray(_model_std(), dtype=np.float32).reshape((1, 1, 3))
    arr = (arr - mean) / (std + 1e-8)

    if layout == "NCHW":
        arr = np.transpose(arr, (2, 0, 1))
    arr = np.expand_dims(arr, axis=0).astype(np.float32)
    return arr


def _score_from_output(raw_output: np.ndarray) -> float:
    output = np.asarray(raw_output).astype(np.float32)

    if output.ndim > 1:
        output = output[0]

    if output.size == 1:
        logit = float(output.reshape(-1)[0])
        return float(1.0 / (1.0 + np.exp(-logit)))

    if output.size >= 2:
        if np.min(output) >= 0 and np.max(output) <= 1 and np.sum(output) <= 1.2:
            probs = output / (np.sum(output) + 1e-9)
        else:
            exp_scores = np.exp(output - np.max(output))
            probs = exp_scores / (np.sum(exp_scores) + 1e-9)
        idx = _fake_class_index()
        idx = idx if 0 <= idx < len(probs) else min(1, len(probs) - 1)
        return float(probs[idx])

    return 0.5


def _predict_image_with_model(file_bytes: bytes) -> Optional[float]:
    global _MODEL_ERROR

    session = _load_model()
    if session is None:
        return None

    try:
        with Image.open(io.BytesIO(file_bytes)) as image:
            input_tensor = _preprocess_image(image)

        input_name = session.get_inputs()[0].name
        output_name = session.get_outputs()[0].name
        output = session.run([output_name], {input_name: input_tensor})[0]
        return _score_from_output(output)
    except Exception as exc:
        _MODEL_ERROR = f"Image inference failed: {exc}"
        return None


def _predict_video_with_model(file_bytes: bytes) -> Optional[float]:
    global _MODEL_ERROR

    session = _load_model()
    if session is None:
        return None

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
            tmp.write(file_bytes)
            tmp_path = tmp.name

        capture = cv2.VideoCapture(tmp_path)
        if not capture.isOpened():
            return None

        frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        if frame_count <= 0:
            capture.release()
            return None

        sample_count = min(8, frame_count)
        sample_indices = np.linspace(0, frame_count - 1, sample_count, dtype=int)
        scores = []

        input_name = session.get_inputs()[0].name
        output_name = session.get_outputs()[0].name

        for frame_index in sample_indices:
            capture.set(cv2.CAP_PROP_POS_FRAMES, int(frame_index))
            ok, frame = capture.read()
            if not ok or frame is None:
                continue

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image = Image.fromarray(rgb)
            input_tensor = _preprocess_image(image)
            try:
                output = session.run([output_name], {input_name: input_tensor})[0]
                scores.append(_score_from_output(output))
            except Exception as exc:
                _MODEL_ERROR = f"Video inference failed: {exc}"
                return None

        capture.release()
        if not scores:
            return None

        return float(np.mean(scores))
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def _fallback_image_score(file_bytes: bytes) -> float:
    with Image.open(io.BytesIO(file_bytes)) as image:
        rgb = image.convert("RGB")
        arr = np.asarray(rgb, dtype=np.float32) / 255.0

    gray = (0.299 * arr[:, :, 0]) + (0.587 * arr[:, :, 1]) + (0.114 * arr[:, :, 2])
    texture = float(np.std(gray))
    color_balance = float(np.mean(np.std(arr, axis=2)))
    grad_x = np.abs(np.diff(gray, axis=1)).mean() if gray.shape[1] > 1 else 0.0
    grad_y = np.abs(np.diff(gray, axis=0)).mean() if gray.shape[0] > 1 else 0.0
    edge_energy = float((grad_x + grad_y) / 2.0)

    if gray.shape[1] > 16:
        boundary_cols = np.arange(8, gray.shape[1], 8)
        boundary_diff = np.abs(gray[:, boundary_cols] - gray[:, boundary_cols - 1]).mean()
        mid_cols = np.arange(4, gray.shape[1], 8)
        mid_diff = np.abs(gray[:, mid_cols] - gray[:, mid_cols - 1]).mean() if len(mid_cols) else 0.0
        blockiness = float(boundary_diff / (mid_diff + 1e-6))
    else:
        blockiness = 1.0

    entropy = _byte_entropy(file_bytes)
    smooth_indicator = min(max((0.12 - edge_energy) / 0.12, 0.0), 1.0)
    low_texture_indicator = min(max((0.22 - texture) / 0.22, 0.0), 1.0)
    blockiness_indicator = min(max((blockiness - 1.03) / 0.40, 0.0), 1.0)
    low_entropy_indicator = min(max((0.84 - entropy) / 0.84, 0.0), 1.0)
    low_color_variation_indicator = min(max((0.12 - color_balance) / 0.12, 0.0), 1.0)

    score = (
        0.35 * smooth_indicator
        + 0.30 * low_texture_indicator
        + 0.15 * blockiness_indicator
        + 0.10 * low_entropy_indicator
        + 0.10 * low_color_variation_indicator
    )
    return float(min(max(score, 0.0), 1.0))


def _fallback_video_score(file_bytes: bytes) -> float:
    entropy = _byte_entropy(file_bytes)
    data = np.frombuffer(file_bytes, dtype=np.uint8)
    if len(data) == 0:
        return 0.0

    max_byte_ratio = float(np.max(np.bincount(data, minlength=256)) / len(data))
    repeated_ratio_indicator = min(max((max_byte_ratio - 0.02) / 0.08, 0.0), 1.0)
    low_entropy_indicator = min(max((0.90 - entropy) / 0.90, 0.0), 1.0)
    size_mb = len(file_bytes) / (1024 * 1024)
    tiny_video_indicator = min(max((2.0 - size_mb) / 2.0, 0.0), 1.0)

    score = (0.45 * low_entropy_indicator) + (0.35 * repeated_ratio_indicator) + (0.20 * tiny_video_indicator)
    return float(min(max(score, 0.0), 1.0))


def run_detection(file_name: str, file_bytes: bytes, content_type: str) -> Dict[str, float | str]:
    media_type = "video" if content_type.startswith("video/") else "image"
    threshold = _decision_threshold()

    if media_type == "image":
        model_score = _predict_image_with_model(file_bytes)
        if model_score is None:
            fake_score = _fallback_image_score(file_bytes)
            threshold = min(threshold, 0.38)
        else:
            fake_score = model_score
    else:
        model_score = _predict_video_with_model(file_bytes)
        if model_score is None:
            fake_score = _fallback_video_score(file_bytes)
            threshold = max(threshold, 0.58)
        else:
            fake_score = model_score

    verdict = "FAKE" if fake_score >= threshold else "REAL"
    confidence = (fake_score if verdict == "FAKE" else (1 - fake_score)) * 100

    return {
        "file_name": file_name,
        "media_type": media_type,
        "fake_score": round(float(fake_score), 4),
        "confidence": round(float(confidence), 2),
        "verdict": verdict,
    }


def get_inference_status() -> Dict[str, str | bool]:
    session = _load_model()
    model_file = _model_path()
    input_shape = None
    if session is not None:
        try:
            input_shape = str(session.get_inputs()[0].shape)
        except Exception:
            input_shape = None

    return {
        "model_path": str(model_file),
        "model_loaded": session is not None,
        "mode": "onnx" if session is not None else "fallback",
        "model_error": _MODEL_ERROR,
        "input_shape": input_shape,
        "threshold": _decision_threshold(),
    }


def get_interference_status() -> Dict[str, str | bool]:
    return get_inference_status()
