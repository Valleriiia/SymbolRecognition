from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
import cv2
import io
import json
import os

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"  # прибираємо зайві логи TF
import tensorflow as tf

app = FastAPI(title="Symbol Recognition ML Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

MODEL_PATH = "model/symbol_cnn.h5"
LABELS_PATH = "model/labels.json"

model = None
labels = None


@app.on_event("startup")
def load_model():
    global model, labels

    if not os.path.exists(MODEL_PATH):
        print("WARNING: Model file not found. Run training first.")
        return

    model = tf.keras.models.load_model(MODEL_PATH)
    print("Model loaded successfully.")

    with open(LABELS_PATH, "r", encoding="utf-8") as f:
        labels = json.load(f)

    print(f"Labels loaded. Classes: {len(labels)}")


def preprocess_image(image_bytes: bytes) -> np.ndarray:
    img = Image.open(io.BytesIO(image_bytes))
    
    # Обробляємо прозорість
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")
        # Визначаємо чи символ темний чи світлий за непрозорими пікселями
        arr_rgba = np.array(img, dtype=np.float32)
        alpha = arr_rgba[:, :, 3]
        rgb = arr_rgba[:, :, :3]
        
        # Беремо тільки непрозорі пікселі
        mask = alpha > 10
        if mask.any():
            visible_pixels = rgb[mask].mean()
            # Якщо символ темний — білий фон, якщо світлий — чорний
            bg_color = (255, 255, 255) if visible_pixels < 127 else (0, 0, 0)
        else:
            bg_color = (255, 255, 255)
        
        background = Image.new("RGB", img.size, bg_color)
        background.paste(img, mask=img.split()[3])
        img = background
    
    img = img.convert("L")
    img = img.resize((64, 64))
    arr = np.array(img, dtype=np.float32)
    
    # Інвертуємо якщо фон світлий
    if arr.mean() > 127:
        arr = 255 - arr
    
    arr = arr / 255.0
    arr = arr.reshape(1, 64, 64, 1)
    return arr


@app.get("/health")
def health():
    return {
        "status": "ok",
        "model_loaded": model is not None,
        "classes": len(labels) if labels else 0
    }


def run_prediction(arr: np.ndarray) -> dict:
    predictions = model.predict(arr, verbose=0)
    probabilities = predictions[0]
    top_indices = np.argsort(probabilities)[::-1][:5]

    results = []
    for idx in top_indices:
        results.append({
            "symbol_id": labels[idx]["id"],
            "name": labels[idx]["name"],
            "category": labels[idx]["category"],
            "confidence": round(float(probabilities[idx]), 4)
        })

    # Якщо впевненість низька — символ невідомий
    CONFIDENCE_THRESHOLD = 0.5
    if results[0]["confidence"] < CONFIDENCE_THRESHOLD:
        return {
            "prediction": {
                "symbol_id": "unknown",
                "name": "Невідомий символ",
                "category": "unknown",
                "confidence": results[0]["confidence"]
            },
            "top5": results
        }

    return {
        "prediction": results[0],
        "top5": results
    }


@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")

    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    image_bytes = await file.read()

    try:
        arr = preprocess_image(image_bytes)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Cannot process image: {str(e)}")

    return run_prediction(arr)


@app.post("/predict-canvas")
async def predict_canvas(file: UploadFile = File(...)):
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")

    image_bytes = await file.read()

    try:
        arr = preprocess_image(image_bytes)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Cannot process canvas image: {str(e)}")

    return run_prediction(arr)