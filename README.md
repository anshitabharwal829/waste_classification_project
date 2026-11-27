# waste_classification_project
The Waste Classification Project is a machine learning-based system that classifies waste into different categories to promote efficient recycling and waste management. The model can distinguish between various types of waste, such as plastic, metal, paper, organic, and hazardous waste, helping individuals and organizations sort waste correctly.
# Features
Image-based waste classification using deep learning.
Supports multiple waste categories.
User-friendly interface for waste identification.
Helps promote sustainability by improving waste sorting accuracy.
# Technologies Used Python
TensorFlow/Keras for deep learning
OpenCV for image processing
Flask/Django for web deployment (if applicable)
NumPy, Pandas for data processing
Matplotlib, Seaborn for data visualization

## Web app

```bash
./run.sh            # then open http://127.0.0.1:8000
```

The first run creates `.venv` and downloads the model (about 155 MB). Use `PORT=9000 ./run.sh` for another port.

- Upload several images, drag and drop, paste, or capture from the camera
- Nine waste categories plus "not recognised", with bin and disposal advice
- Confidence scores and a low-confidence warning
- History with search, filter, correction, delete and CSV export
- Insights dashboard, searchable disposal guide, light and dark themes

**Model:** the app uses a pretrained CLIP ViT-B/32 (quantized, ONNX Runtime, CPU) in zero-shot mode. It does not use the CNN in `practical.ipynb`, which was not saved. Its accuracy on this project's dataset has not been measured. Edit the prompts in `app/categories.py` to tune it.

Tests: `.venv/bin/python -m unittest discover tests` (the API tests also need `httpx2`: `uv pip install --python .venv/bin/python httpx2`).

