import os
import numpy as np
import json
import matplotlib.pyplot as plt
from PIL import Image
from sklearn.model_selection import train_test_split
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
from sklearn.utils.class_weight import compute_class_weight

print("TensorFlow version:", tf.__version__)

DATASET_DIR = "../dataset/images"
MODEL_PATH = "../ml-service/model/symbol_cnn.h5"
LABELS_PATH = "../ml-service/model/labels.json"
IMG_SIZE = 64
BATCH_SIZE = 32
EPOCHS = 30

# ── Завантаження датасету ────────────────────────────────────────
print("\nЗавантажуємо датасет...")
images = []
labels_int = []
class_names = []

for class_name in sorted(os.listdir(DATASET_DIR)):
    class_dir = os.path.join(DATASET_DIR, class_name)
    if not os.path.isdir(class_dir):
        continue
    files = [f for f in os.listdir(class_dir) if f.endswith(".png")]
    if len(files) == 0:
        continue
    class_idx = len(class_names)
    class_names.append(class_name)
    for fname in files:
        path = os.path.join(class_dir, fname)
        try:
            img = Image.open(path).convert("L")
            img = img.resize((IMG_SIZE, IMG_SIZE))
            arr = np.array(img, dtype=np.float32) / 255.0
            images.append(arr)
            labels_int.append(class_idx)
        except Exception as e:
            print(f"Помилка з {path}: {e}")

images = np.array(images).reshape(-1, IMG_SIZE, IMG_SIZE, 1)
labels_int = np.array(labels_int)

print(f"Класів: {len(class_names)}")
print(f"Зображень: {len(images)}")

# ── Підготовка даних ─────────────────────────────────────────────
labels_cat = keras.utils.to_categorical(labels_int, num_classes=len(class_names))

X_train, X_test, y_train, y_test = train_test_split(
    images, labels_cat,
    test_size=0.2,
    random_state=42,
    stratify=labels_int
)
X_train, X_val, y_train, y_val = train_test_split(
    X_train, y_train,
    test_size=0.1,
    random_state=42
)

print(f"Train: {len(X_train)}, Val: {len(X_val)}, Test: {len(X_test)}")

class_weights = compute_class_weight(
    class_weight="balanced",
    classes=np.unique(labels_int),
    y=labels_int
)
class_weight_dict = dict(enumerate(class_weights))
print("Class weights computed")

# ── Модель ───────────────────────────────────────────────────────
model = keras.Sequential([
    layers.Conv2D(32, (3, 3), activation="relu", padding="same",
                  input_shape=(IMG_SIZE, IMG_SIZE, 1)),
    layers.BatchNormalization(),
    layers.Conv2D(32, (3, 3), activation="relu", padding="same"),
    layers.MaxPooling2D(2, 2),
    layers.Dropout(0.25),

    layers.Conv2D(64, (3, 3), activation="relu", padding="same"),
    layers.BatchNormalization(),
    layers.Conv2D(64, (3, 3), activation="relu", padding="same"),
    layers.MaxPooling2D(2, 2),
    layers.Dropout(0.25),

    layers.Conv2D(128, (3, 3), activation="relu", padding="same"),
    layers.BatchNormalization(),
    layers.Conv2D(128, (3, 3), activation="relu", padding="same"),
    layers.MaxPooling2D(2, 2),
    layers.Dropout(0.25),

    layers.Flatten(),
    layers.Dense(256, activation="relu"),
    layers.BatchNormalization(),
    layers.Dropout(0.5),
    layers.Dense(len(class_names), activation="softmax"),
])

model.summary()

model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=0.001),
    loss="categorical_crossentropy",
    metrics=["accuracy"]
)

# ── Навчання ─────────────────────────────────────────────────────
os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)

callbacks = [
    keras.callbacks.EarlyStopping(
        monitor="val_accuracy",
        patience=5,
        restore_best_weights=True,
        verbose=1
    ),
    keras.callbacks.ReduceLROnPlateau(
        monitor="val_loss",
        factor=0.5,
        patience=3,
        verbose=1
    ),
    keras.callbacks.ModelCheckpoint(
        MODEL_PATH,
        monitor="val_accuracy",
        save_best_only=True,
        verbose=1
    ),
]

print("\nПочинаємо навчання...")
history = model.fit(
    X_train, y_train,
    validation_data=(X_val, y_val),
    epochs=EPOCHS,
    batch_size=BATCH_SIZE,
    callbacks=callbacks,
    class_weight=class_weight_dict,
)

# ── Оцінка ───────────────────────────────────────────────────────
test_loss, test_acc = model.evaluate(X_test, y_test, verbose=0)
print(f"\nTest accuracy: {test_acc*100:.1f}%")
print(f"Test loss:     {test_loss:.4f}")

# ── Графіки ──────────────────────────────────────────────────────
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

ax1.plot(history.history["accuracy"], label="Train")
ax1.plot(history.history["val_accuracy"], label="Val")
ax1.set_title("Accuracy")
ax1.set_xlabel("Epoch")
ax1.legend()
ax1.grid(True, alpha=0.3)

ax2.plot(history.history["loss"], label="Train")
ax2.plot(history.history["val_loss"], label="Val")
ax2.set_title("Loss")
ax2.set_xlabel("Epoch")
ax2.legend()
ax2.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("training_history.png")
plt.show()
print("Графік збережено в training_history.png")

# ── Labels.json ──────────────────────────────────────────────────
labels_data = []
for name in class_names:
    category = name.split("_")[0]
    human_name = " ".join(name.split("_")[1:]).title()
    labels_data.append({
        "id": name,
        "name": human_name,
        "category": category
    })

with open(LABELS_PATH, "w", encoding="utf-8") as f:
    json.dump(labels_data, f, ensure_ascii=False, indent=2)

print(f"Збережено {len(labels_data)} класів в labels.json")