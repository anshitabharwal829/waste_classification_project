"""Fetch the quantized CLIP ONNX files used by the web app (about 155 MB, once)."""
import urllib.request
from pathlib import Path

BASE = "https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/main/"
FILES = ["onnx/vision_model_quantized.onnx", "onnx/text_model_quantized.onnx", "tokenizer.json"]
MODEL_DIR = Path(__file__).parent / "models"


def main():
    MODEL_DIR.mkdir(exist_ok=True)
    for name in FILES:
        target = MODEL_DIR / Path(name).name
        if target.exists():
            continue
        print(f"Downloading {target.name} ...", flush=True)
        part = target.with_suffix(target.suffix + ".part")
        urllib.request.urlretrieve(BASE + name, part)
        part.rename(target)  # only a complete download gets the final name
    print("Model ready.")


if __name__ == "__main__":
    main()
