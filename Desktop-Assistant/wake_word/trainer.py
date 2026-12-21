from pathlib import Path


def training_status(root_dir: Path) -> dict:
    model_path = root_dir / "models" / "hey_arc.onnx"
    positive_dir = root_dir / "data" / "training" / "positive"
    negative_dir = root_dir / "data" / "training" / "negative"
    return {
        "model_exists": model_path.exists(),
        "positive_data_exists": positive_dir.exists(),
        "negative_data_exists": negative_dir.exists(),
    }
