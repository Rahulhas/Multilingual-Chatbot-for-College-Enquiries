from pathlib import Path


def resolve_hey_arc_model(root_dir: Path, wake_word: str, configured_path: str = "") -> str:
    if configured_path:
        return configured_path
    if wake_word.casefold() == "hey arc":
        return str(root_dir / "models" / "hey_arc.onnx")
    return ""
