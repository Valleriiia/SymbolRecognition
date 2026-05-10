import os
import numpy as np
import json
import matplotlib.pyplot as plt
import seaborn as sns
from PIL import Image
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
import tensorflow as tf
from tensorflow import keras

DATASET_DIR = "../dataset/images"
MODEL_PATH = "../ml-service/model/symbol_cnn.h5"
LABELS_PATH = "../ml-service/model/labels.json"
IMG_SIZE = 64

# ── Завантаження ─────────────────────────────────────────────────
print("Завантажуємо модель і датасет...")
model = keras.models.load_model(MODEL_PATH)

with open(LABELS_PATH, "r", encoding="utf-8") as f:
    labels = json.load(f)

class_names = [l["id"] for l in labels]

images = []
labels_int = []

for class_name in sorted(os.listdir(DATASET_DIR)):
    class_dir = os.path.join(DATASET_DIR, class_name)
    if not os.path.isdir(class_dir):
        continue
    if class_name not in class_names:
        continue

    class_idx = class_names.index(class_name)
    files = [f for f in os.listdir(class_dir) if f.endswith(".png")]

    for fname in files:
        path = os.path.join(class_dir, fname)
        try:
            img = Image.open(path).convert("L").resize((IMG_SIZE, IMG_SIZE))
            arr = np.array(img, dtype=np.float32) / 255.0
            images.append(arr)
            labels_int.append(class_idx)
        except Exception:
            pass

images = np.array(images).reshape(-1, IMG_SIZE, IMG_SIZE, 1)
labels_int = np.array(labels_int)

# Беремо тестову вибірку (та сама що при навчанні)
_, X_test, _, y_test = train_test_split(
    images, labels_int,
    test_size=0.2,
    random_state=42,
    stratify=labels_int
)

print(f"Тестових зображень: {len(X_test)}")

# ── Передбачення ─────────────────────────────────────────────────
print("Робимо передбачення...")
y_pred_proba = model.predict(X_test, verbose=1)
y_pred = np.argmax(y_pred_proba, axis=1)

# ── Загальна точність ─────────────────────────────────────────────
accuracy = (y_pred == y_test).mean()
print(f"\nЗагальна точність: {accuracy*100:.1f}%")

# ── Точність по категоріях ────────────────────────────────────────
print("\nТочність по категоріях:")
categories = {}
for idx, (true, pred) in enumerate(zip(y_test, y_pred)):
    cat = class_names[true].split("_")[0]
    if cat not in categories:
        categories[cat] = {"correct": 0, "total": 0}
    categories[cat]["total"] += 1
    if true == pred:
        categories[cat]["correct"] += 1

for cat, stats in sorted(categories.items()):
    acc = stats["correct"] / stats["total"] * 100
    bar = "█" * int(acc / 5) + "░" * (20 - int(acc / 5))
    print(f"  {cat:<20} {bar} {acc:.1f}%")

# ── Найгірші класи ────────────────────────────────────────────────
print("\nНайгірші 10 класів:")
per_class_acc = {}
for true, pred in zip(y_test, y_pred):
    name = class_names[true]
    if name not in per_class_acc:
        per_class_acc[name] = {"correct": 0, "total": 0}
    per_class_acc[name]["total"] += 1
    if true == pred:
        per_class_acc[name]["correct"] += 1

worst = sorted(
    per_class_acc.items(),
    key=lambda x: x[1]["correct"] / x[1]["total"]
)[:10]

for name, stats in worst:
    acc = stats["correct"] / stats["total"] * 100
    print(f"  {name:<35} {acc:.1f}%  ({stats['correct']}/{stats['total']})")

# ── Найчастіші помилки ────────────────────────────────────────────
print("\nНайчастіші помилки (що з чим плутається):")
errors = {}
for true, pred in zip(y_test, y_pred):
    if true != pred:
        key = (class_names[true], class_names[pred])
        errors[key] = errors.get(key, 0) + 1

top_errors = sorted(errors.items(), key=lambda x: x[1], reverse=True)[:10]
for (true_name, pred_name), count in top_errors:
    print(f"  {true_name:<30} → {pred_name:<30} {count}x")

# ── Матриця помилок для найгірших класів ─────────────────────────
worst_names = [name for name, _ in worst]
worst_indices = [class_names.index(n) for n in worst_names]

mask = np.isin(y_test, worst_indices)
y_test_worst = y_test[mask]
y_pred_worst = y_pred[mask]

if len(y_test_worst) > 0:
    cm = confusion_matrix(y_test_worst, y_pred_worst, labels=worst_indices)
    short_names = [n.split("_", 1)[1][:12] for n in worst_names]

    plt.figure(figsize=(12, 10))
    sns.heatmap(
        cm, annot=True, fmt="d",
        xticklabels=short_names,
        yticklabels=short_names,
        cmap="Purples"
    )
    plt.title("Матриця помилок — найгірші класи")
    plt.ylabel("Справжній клас")
    plt.xlabel("Передбачений клас")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig("confusion_matrix.png", dpi=150)
    plt.show()
    print("\nМатрицю збережено в confusion_matrix.png")

# ── Приклади помилок ──────────────────────────────────────────────
wrong_idx = np.where(y_pred != y_test)[0]
if len(wrong_idx) > 0:
    sample = wrong_idx[:min(16, len(wrong_idx))]
    fig, axes = plt.subplots(4, 4, figsize=(12, 12))
    axes = axes.flatten()

    for i, idx in enumerate(sample):
        axes[i].imshow(X_test[idx].reshape(IMG_SIZE, IMG_SIZE), cmap="gray")
        true_name = class_names[y_test[idx]].split("_", 1)[1]
        pred_name = class_names[y_pred[idx]].split("_", 1)[1]
        conf = y_pred_proba[idx][y_pred[idx]] * 100
        axes[i].set_title(
            f"Є: {true_name}\nВизнано: {pred_name}\n{conf:.0f}%",
            fontsize=7, color="red"
        )
        axes[i].axis("off")

    for i in range(len(sample), 16):
        axes[i].axis("off")

    plt.suptitle("Приклади помилкових розпізнавань", fontsize=12)
    plt.tight_layout()
    plt.savefig("wrong_predictions.png", dpi=150)
    plt.show()
    print("Приклади помилок збережено в wrong_predictions.png")