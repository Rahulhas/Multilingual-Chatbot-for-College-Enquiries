import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import yaml


def validate_dataset(root: Path) -> tuple[dict[str, list[Path]], dict[str, list[Path]]]:
    positive = {
        split: list((root / "data" / "training" / "positive" / split).glob("*.wav"))
        for split in ("train", "validation", "test")
    }
    negative = {
        split: list((root / "data" / "training" / "negative" / split).glob("*.wav"))
        for split in ("train", "validation", "test")
    }
    missing_positive = [split for split, files in positive.items() if not files]
    missing_negative = [split for split, files in negative.items() if not files]
    if missing_positive or missing_negative:
        raise SystemExit(
            "Training and independent test/validation datasets are required. "
            f"Missing positive splits: {missing_positive}; missing negative splits: {missing_negative}."
        )
    overlap = set(p.name for p in positive["train"]) & set(p.name for p in positive["test"])
    if overlap:
        raise SystemExit("Positive train/test filenames overlap; independent split required.")
    return positive, negative


def stage_openwakeword_data(root: Path, positive: dict, negative: dict) -> Path:
    model_dir = root / "data" / "openwakeword" / "hey_arc"
    staging = {
        "positive_train": model_dir / "positive_train",
        "positive_test": model_dir / "positive_test",
        "negative_train": model_dir / "negative_train",
        "negative_test": model_dir / "negative_test",
    }
    for directory in staging.values():
        directory.mkdir(parents=True, exist_ok=True)
        for existing in directory.glob("*.wav"):
            existing.unlink()
    for source in positive["train"]:
        shutil.copy2(source, staging["positive_train"] / source.name)
    for source in positive["test"]:
        shutil.copy2(source, staging["positive_test"] / source.name)
    for source in negative["train"]:
        shutil.copy2(source, staging["negative_train"] / source.name)
    for source in negative["test"]:
        shutil.copy2(source, staging["negative_test"] / source.name)
    return model_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the openWakeWord Hey Arc training pipeline.")
    parser.add_argument("--config", default="config/hey_arc_training.json")
    parser.add_argument("--output", default="models/hey_arc.onnx")
    parser.add_argument("--training-config", default="config/openwakeword_hey_arc.yml")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    config_path = root / args.config
    if not config_path.exists():
        raise SystemExit(f"Training config not found: {config_path}")
    config = json.loads(config_path.read_text(encoding="utf-8"))

    positive, negative = validate_dataset(root)
    model_dir = stage_openwakeword_data(root, positive, negative)

    training_config = root / args.training_config
    if not training_config.exists():
        raise SystemExit(f"openWakeWord training config not found: {training_config}")
    config = yaml.safe_load(training_config.read_text(encoding="utf-8"))
    false_positive_path = Path(config["false_positive_validation_data_path"])
    if not false_positive_path.is_absolute():
        false_positive_path = root / false_positive_path
    if not false_positive_path.exists():
        raise SystemExit(
            f"False-positive validation numpy file is required: {false_positive_path}"
        )
    for key in ("rir_paths", "background_paths"):
        for configured_dir in config.get(key, []):
            directory = Path(configured_dir)
            if not directory.is_absolute():
                directory = root / directory
            if not directory.exists():
                raise SystemExit(
                    f"Training resource directory required for {key}: {directory}"
                )

    command = [
        sys.executable,
        "-m",
        "openwakeword.train",
        "--training_config",
        str(training_config),
        "--augment_clips",
        "--train_model",
    ]
    print("Running openWakeWord training module:")
    print(" ".join(command))
    try:
        result = subprocess.run(command, cwd=root, check=False)
    except FileNotFoundError as exc:
        raise SystemExit(f"Python environment cannot run training: {exc}") from exc
    if result.returncode != 0:
        raise SystemExit(
            f"openWakeWord training failed with exit code {result.returncode}; no model status will be marked trained."
        )
    output_path = root / args.output
    if not output_path.exists():
        raise SystemExit("Training exited successfully but the ONNX model was not produced.")
    print(f"Training produced {output_path}")
    metadata_path = root / "models" / "model_metadata.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    metadata["model_status"] = "trained_unverified"
    metadata["onnx_path"] = str(output_path.relative_to(root)).replace("\\", "/")
    metadata["training_completed"] = True
    metadata["independent_evaluation_completed"] = False
    metadata["note"] = "ONNX file was produced. Independent test metrics are required before deployment."
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
