"""Zero-shot waste classification with CLIP running on ONNX Runtime (CPU)."""
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image
from tokenizers import Tokenizer

from .categories import ALL

MODEL_DIR = Path(__file__).resolve().parent.parent / "models"
MEAN = np.array([0.48145466, 0.4578275, 0.40821073], dtype=np.float32)
STD = np.array([0.26862954, 0.26130258, 0.27577711], dtype=np.float32)
SIZE = 224


def _normalise(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def preprocess(image):
    image = image.convert("RGB")
    scale = SIZE / min(image.size)
    w, h = (max(SIZE, round(d * scale)) for d in image.size)
    image = image.resize((w, h), Image.Resampling.BICUBIC)
    left, top = (w - SIZE) // 2, (h - SIZE) // 2
    image = image.crop((left, top, left + SIZE, top + SIZE))
    pixels = (np.asarray(image, dtype=np.float32) / 255.0 - MEAN) / STD
    return pixels.transpose(2, 0, 1)[None]


class Classifier:
    def __init__(self, model_dir=MODEL_DIR):
        providers = ["CPUExecutionProvider"]
        self.vision = ort.InferenceSession(str(model_dir / "vision_model_quantized.onnx"), providers=providers)
        self.text_features = self._encode_categories(model_dir, providers)

    def _encode_categories(self, model_dir, providers):
        """One embedding per category (mean of its prompts), computed once."""
        tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        text = ort.InferenceSession(str(model_dir / "text_model_quantized.onnx"), providers=providers)
        features = []
        for category in ALL:
            embeddings = []
            for prompt in category["prompts"]:
                ids = np.array([tokenizer.encode(f"a photo of {prompt}").ids], dtype=np.int64)
                embeddings.append(text.run(["text_embeds"], {"input_ids": ids})[0][0])
            features.append(_normalise(_normalise(np.array(embeddings)).mean(axis=0)))
        return np.array(features)

    def predict(self, image):
        """Return [(category_id, probability), ...], most likely first."""
        embedding = self.vision.run(["image_embeds"], {"pixel_values": preprocess(image)})[0][0]
        logits = 100.0 * self.text_features @ _normalise(embedding)
        probs = np.exp(logits - logits.max())
        probs /= probs.sum()
        order = np.argsort(probs)[::-1]
        return [(ALL[i]["id"], float(probs[i])) for i in order]
