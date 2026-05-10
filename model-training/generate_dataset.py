import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageTransform
import random
import math

OUTPUT_DIR = "../dataset/images"
IMG_SIZE = 64
VARIATIONS = 200  # базове значення

VARIATIONS_BY_CATEGORY = {
    "geometric": 400,
    "alchemy": 350,
    "occult": 350,
    "slavic": 350,
    "religious": 350,
    "runes": 300,
    "zodiac": 300,
}

os.makedirs(OUTPUT_DIR, exist_ok=True)


def augment(img):
    arr = np.array(img, dtype=np.float32)

    angle = random.uniform(-30, 30)
    img = Image.fromarray(arr.astype(np.uint8)).rotate(
        angle, fillcolor=0, expand=False
    )
    arr = np.array(img, dtype=np.float32)

    scale = random.uniform(0.9, 1.05)
    new_size = int(IMG_SIZE * scale)
    img = Image.fromarray(arr.astype(np.uint8)).resize(
        (new_size, new_size), Image.LANCZOS
    )
    result = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    offset = (IMG_SIZE - new_size) // 2
    if new_size <= IMG_SIZE:
        result.paste(img, (offset, offset))
    else:
        crop_offset = (new_size - IMG_SIZE) // 2
        result.paste(img.crop((
            crop_offset, crop_offset,
            crop_offset + IMG_SIZE, crop_offset + IMG_SIZE
        )), (0, 0))
    arr = np.array(result, dtype=np.float32)

    shift_x = random.randint(-2, 2)
    shift_y = random.randint(-2, 2)
    shifted = np.zeros_like(arr)
    x1, x2 = max(0, shift_x), min(IMG_SIZE, IMG_SIZE + shift_x)
    y1, y2 = max(0, shift_y), min(IMG_SIZE, IMG_SIZE + shift_y)
    sx1, sx2 = max(0, -shift_x), min(IMG_SIZE, IMG_SIZE - shift_x)
    sy1, sy2 = max(0, -shift_y), min(IMG_SIZE, IMG_SIZE - shift_y)
    shifted[y1:y2, x1:x2] = arr[sy1:sy2, sx1:sx2]
    arr = shifted

    thickness = random.choice([-1, 0, 0, 1, 2])
    if thickness > 0:
        img_tmp = Image.fromarray(arr.astype(np.uint8))
        for _ in range(thickness):
            img_tmp = img_tmp.filter(ImageFilter.MaxFilter(3))
        arr = np.array(img_tmp, dtype=np.float32)
    elif thickness < 0:
        img_tmp = Image.fromarray(arr.astype(np.uint8))
        img_tmp = img_tmp.filter(ImageFilter.MinFilter(1))
        arr = np.array(img_tmp, dtype=np.float32)

    noise = np.random.normal(0, random.uniform(0, 15), arr.shape)
    arr = np.clip(arr + noise, 0, 255)

    if random.random() < 0.3:
        img_tmp = Image.fromarray(arr.astype(np.uint8))
        img_tmp = img_tmp.filter(ImageFilter.GaussianBlur(radius=random.uniform(0.5, 1.5)))
        arr = np.array(img_tmp, dtype=np.float32)

    brightness = random.uniform(0.7, 1.3)
    arr = np.clip(arr * brightness, 0, 255)

    if random.random() < 0.2:
        arr = np.array(Image.fromarray(arr.astype(np.uint8)), dtype=np.float32)
        # Легка еластична деформація через зміщення пікселів
        dx = np.random.uniform(-1.5, 1.5, (IMG_SIZE, IMG_SIZE)).astype(np.float32)
        dy = np.random.uniform(-1.5, 1.5, (IMG_SIZE, IMG_SIZE)).astype(np.float32)
        x, y = np.meshgrid(np.arange(IMG_SIZE), np.arange(IMG_SIZE))
        map_x = np.clip(x + dx, 0, IMG_SIZE - 1)
        map_y = np.clip(y + dy, 0, IMG_SIZE - 1)
        ix = np.clip(np.round(map_x).astype(np.int32), 0, IMG_SIZE - 1)
        iy = np.clip(np.round(map_y).astype(np.int32), 0, IMG_SIZE - 1)
        arr = arr[iy, ix]

    return arr.astype(np.uint8)


def save_variations(base_img, class_name, count=None):
    if count is None:
        category = class_name.split("_")[0]
        count = VARIATIONS_BY_CATEGORY.get(category, VARIATIONS)
    
    class_dir = os.path.join(OUTPUT_DIR, class_name)
    os.makedirs(class_dir, exist_ok=True)
    for i in range(count):
        aug = augment(base_img)
        Image.fromarray(aug).save(os.path.join(class_dir, f"{i:04d}.png"))


def draw_symbol_from_file(path):
    img = Image.open(path).convert("L")
    img = img.resize((IMG_SIZE, IMG_SIZE), Image.LANCZOS)
    arr = np.array(img, dtype=np.float32)

    # Інвертуємо якщо фон білий (символ темний)
    if arr.mean() > 127:
        arr = 255 - arr

    # Нормалізуємо яскравість — розтягуємо діапазон до 0-255
    min_val = arr.min()
    max_val = arr.max()
    if max_val - min_val > 10:
        arr = (arr - min_val) / (max_val - min_val) * 255

    # Бінаризація — прибираємо сірість, залишаємо чіткі лінії
    threshold = 80
    arr = np.where(arr > threshold, 255, 0).astype(np.float32)

    # Якщо символ займає менше 2% пікселів — зображення порожнє, пропускаємо
    if (arr > 0).mean() < 0.02:
        return None

    # Якщо символ займає більше 60% — лінії задубілі, стоншуємо
    if (arr > 0).mean() > 0.60:
        img_tmp = Image.fromarray(arr.astype(np.uint8))
        img_tmp = img_tmp.filter(ImageFilter.MinFilter(3))
        arr = np.array(img_tmp, dtype=np.float32)

    return Image.fromarray(arr.astype(np.uint8))


# ── Геометричні символи ──────────────────────────────────────────

def make_triangle():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy, r = IMG_SIZE // 2, IMG_SIZE // 2, IMG_SIZE // 2 - 8
    pts = [
        (cx + r * math.cos(math.radians(a - 90)),
         cy + r * math.sin(math.radians(a - 90)))
        for a in [0, 120, 240]
    ]
    lw = random.randint(2, 4)
    d.polygon(pts, outline=255)
    return img


def make_circle():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    m = 8
    lw = random.randint(2, 4)
    d.ellipse([m, m, IMG_SIZE - m, IMG_SIZE - m], outline=255, width=lw)
    return img


def make_square():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    m = 10
    lw = random.randint(2, 4)
    d.rectangle([m, m, IMG_SIZE - m, IMG_SIZE - m], outline=255, width=lw)
    return img


def make_diamond():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy = IMG_SIZE // 2, IMG_SIZE // 2
    w = IMG_SIZE // 2 - 10
    h = IMG_SIZE // 2 - 4
    pts = [(cx, cy - h), (cx + w, cy), (cx, cy + h), (cx - w, cy)]
    d.polygon(pts, outline=255)
    return img


def make_pentagon():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy, r = IMG_SIZE // 2, IMG_SIZE // 2, IMG_SIZE // 2 - 6
    pts = [
        (cx + r * math.cos(math.radians(a - 90)),
         cy + r * math.sin(math.radians(a - 90)))
        for a in range(0, 360, 72)
    ]
    d.polygon(pts, outline=255)
    return img


def make_hexagon():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy, r = IMG_SIZE // 2, IMG_SIZE // 2, IMG_SIZE // 2 - 6
    pts = [
        (cx + r * math.cos(math.radians(a)),
         cy + r * math.sin(math.radians(a)))
        for a in range(0, 360, 60)
    ]
    d.polygon(pts, outline=255)
    return img


def make_spiral():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy = IMG_SIZE // 2, IMG_SIZE // 2
    points = []
    for i in range(300):
        angle = 0.1 * i
        r = 1.5 * angle
        x = cx + r * math.cos(angle)
        y = cy + r * math.sin(angle)
        if 0 <= x < IMG_SIZE and 0 <= y < IMG_SIZE:
            points.append((x, y))
    if len(points) > 1:
        d.line(points, fill=255, width=2)
    return img


def make_infinity():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    points = []
    for i in range(360):
        t = math.radians(i)
        scale = IMG_SIZE // 2 - 8
        x = IMG_SIZE // 2 + int(scale * math.cos(t) / (1 + math.sin(t) ** 2))
        y = IMG_SIZE // 2 + int(scale * math.sin(t) * math.cos(t) / (1 + math.sin(t) ** 2))
        points.append((x, y))
    d.line(points, fill=255, width=2)
    return img


def make_cross():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy = IMG_SIZE // 2, IMG_SIZE // 2
    lw = random.randint(3, 5)
    m = 10
    d.line([(cx, m), (cx, IMG_SIZE - m)], fill=255, width=lw)
    d.line([(m, cy), (IMG_SIZE - m, cy)], fill=255, width=lw)
    return img


def make_arrow():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy = IMG_SIZE // 2, IMG_SIZE // 2
    lw = 3
    d.line([(10, cy), (IMG_SIZE - 10, cy)], fill=255, width=lw)
    d.line([(IMG_SIZE - 20, cy - 10), (IMG_SIZE - 10, cy)], fill=255, width=lw)
    d.line([(IMG_SIZE - 20, cy + 10), (IMG_SIZE - 10, cy)], fill=255, width=lw)
    return img


# ── Окультні символи ─────────────────────────────────────────────

def make_pentagram():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy, r = IMG_SIZE // 2, IMG_SIZE // 2, IMG_SIZE // 2 - 6
    pts = [
        (cx + r * math.cos(math.radians(a - 90)),
         cy + r * math.sin(math.radians(a - 90)))
        for a in range(0, 360, 72)
    ]
    order = [0, 2, 4, 1, 3, 0]
    lw = random.randint(2, 3)
    for i in range(len(order) - 1):
        d.line([pts[order[i]], pts[order[i + 1]]], fill=255, width=lw)
    return img


def make_pentacle():
    img = make_pentagram()
    d = ImageDraw.Draw(img)
    m = 6
    lw = random.randint(2, 3)
    d.ellipse([m, m, IMG_SIZE - m, IMG_SIZE - m], outline=255, width=lw)
    return img


def make_hexagram():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy, r = IMG_SIZE // 2, IMG_SIZE // 2, IMG_SIZE // 2 - 6
    lw = random.randint(2, 3)
    for offset in [0, 60]:
        pts = [
            (cx + r * math.cos(math.radians(a + offset)),
             cy + r * math.sin(math.radians(a + offset)))
            for a in range(0, 360, 120)
        ]
        d.polygon(pts, outline=255)
    return img


def make_ouroboros():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    m = 8
    lw = random.randint(4, 7)
    d.ellipse([m, m, IMG_SIZE - m, IMG_SIZE - m], outline=255, width=lw)
    # Голова змії — трикутник
    cx = IMG_SIZE // 2
    d.polygon([(cx - 6, m - 2), (cx + 6, m - 2), (cx, m + 8)], fill=255)
    return img


def make_all_seeing_eye():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy = IMG_SIZE // 2, IMG_SIZE // 2
    # Трикутник
    r = IMG_SIZE // 2 - 6
    pts = [
        (cx, cy - r),
        (cx + r, cy + r // 2),
        (cx - r, cy + r // 2),
    ]
    d.polygon(pts, outline=255)
    # Око всередині
    d.ellipse([cx - 8, cy - 4, cx + 8, cy + 4], outline=255, width=2)
    d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=255)
    return img


def make_chaos_star():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy = IMG_SIZE // 2, IMG_SIZE // 2
    r = IMG_SIZE // 2 - 8
    lw = random.randint(2, 3)
    for a in range(0, 360, 45):
        x = cx + r * math.cos(math.radians(a))
        y = cy + r * math.sin(math.radians(a))
        d.line([(cx, cy), (x, y)], fill=255, width=lw)
        # Стрілка
        angle_r = math.radians(a)
        tip_x, tip_y = x, y
        left_x = tip_x + 6 * math.cos(angle_r + math.pi * 0.8)
        left_y = tip_y + 6 * math.sin(angle_r + math.pi * 0.8)
        right_x = tip_x + 6 * math.cos(angle_r - math.pi * 0.8)
        right_y = tip_y + 6 * math.sin(angle_r - math.pi * 0.8)
        d.line([(tip_x, tip_y), (left_x, left_y)], fill=255, width=lw)
        d.line([(tip_x, tip_y), (right_x, right_y)], fill=255, width=lw)
    return img


# ── Знаки зодіаку (через Unicode символи) ────────────────────────

ZODIAC_SYMBOLS = {
    "zodiac_aries": "♈", "zodiac_taurus": "♉",
    "zodiac_gemini": "♊", "zodiac_cancer": "♋",
    "zodiac_leo": "♌", "zodiac_virgo": "♍",
    "zodiac_libra": "♎", "zodiac_scorpio": "♏",
    "zodiac_sagittarius": "♐", "zodiac_capricorn": "♑",
    "zodiac_aquarius": "♒", "zodiac_pisces": "♓",
}

RUNE_SYMBOLS = {
    "rune_fehu": "ᚠ", "rune_uruz": "ᚢ", "rune_thurisaz": "ᚦ",
    "rune_ansuz": "ᚨ", "rune_raido": "ᚱ", "rune_kenaz": "ᚲ",
    "rune_gebo": "ᚷ", "rune_wunjo": "ᚹ", "rune_hagalaz": "ᚺ",
    "rune_nauthiz": "ᚾ", "rune_isa": "ᛁ", "rune_jera": "ᛃ",
    "rune_eihwaz": "ᛇ", "rune_perthro": "ᛈ", "rune_algiz": "ᛉ",
    "rune_sowilo": "ᛊ", "rune_tiwaz": "ᛏ", "rune_berkano": "ᛒ",
    "rune_ehwaz": "ᛖ", "rune_mannaz": "ᛗ", "rune_laguz": "ᛚ",
    "rune_ingwaz": "ᛜ", "rune_dagaz": "ᛞ", "rune_othalan": "ᛟ",
}


def make_rune_symbol(char):
    return make_unicode_symbol(char, font_path="C:/Windows/Fonts/NotoSansRunic-Regular.ttf")

def make_unicode_symbol(char, font_size=44, font_path="C:/Windows/Fonts/seguisym.ttf"):
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(font_path, font_size)
    except Exception:
        font = ImageFont.load_default()
    bbox = d.textbbox((0, 0), char, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (IMG_SIZE - tw) // 2 - bbox[0]
    y = (IMG_SIZE - th) // 2 - bbox[1]
    d.text((x, y), char, fill=255, font=font)
    return img


# ── Алхімічні символи ────────────────────────────────────────────

def make_alchemy_fire():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy, r = IMG_SIZE // 2, IMG_SIZE // 2, IMG_SIZE // 2 - 8
    pts = [(cx, cy - r), (cx + r, cy + r), (cx - r, cy + r)]
    d.polygon(pts, outline=255)
    return img


def make_alchemy_water():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy, r = IMG_SIZE // 2, IMG_SIZE // 2, IMG_SIZE // 2 - 8
    pts = [(cx, cy + r), (cx + r, cy - r), (cx - r, cy - r)]
    d.polygon(pts, outline=255)
    return img


def make_alchemy_earth():
    img = make_alchemy_water()
    d = ImageDraw.Draw(img)
    cx, cy, r = IMG_SIZE // 2, IMG_SIZE // 2, IMG_SIZE // 2 - 8
    d.line([(cx - r + 4, cy), (cx + r - 4, cy)], fill=255, width=2)
    return img


def make_alchemy_air():
    img = make_alchemy_fire()
    d = ImageDraw.Draw(img)
    cx, cy, r = IMG_SIZE // 2, IMG_SIZE // 2, IMG_SIZE // 2 - 8
    d.line([(cx - r + 4, cy), (cx + r - 4, cy)], fill=255, width=2)
    return img


def make_alchemy_sulfur():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx = IMG_SIZE // 2
    r = 12
    # Трикутник вгорі
    d.polygon([(cx, 8), (cx + r, 8 + r * 2), (cx - r, 8 + r * 2)], outline=255)
    # Хрест знизу
    mid = 8 + r * 2 + 4
    d.line([(cx, mid), (cx, IMG_SIZE - 8)], fill=255, width=2)
    d.line([(cx - 10, mid + 8), (cx + 10, mid + 8)], fill=255, width=2)
    return img


def make_alchemy_salt():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy, r = IMG_SIZE // 2, IMG_SIZE // 2, IMG_SIZE // 2 - 8
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=255, width=2)
    d.line([(cx - r, cy), (cx + r, cy)], fill=255, width=2)
    return img


def make_alchemy_mercury():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx = IMG_SIZE // 2
    r = 10
    # Коло
    d.ellipse([cx - r, 12, cx + r, 12 + r * 2], outline=255, width=2)
    # Хрест
    d.line([(cx, 12 + r * 2), (cx, IMG_SIZE - 12)], fill=255, width=2)
    d.line([(cx - 10, 12 + r * 2 + 8), (cx + 10, 12 + r * 2 + 8)], fill=255, width=2)
    # Ріжки
    d.arc([cx - r, 6, cx + r, 18], 200, 340, fill=255, width=2)
    return img


def make_alchemy_gold():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy, r = IMG_SIZE // 2, IMG_SIZE // 2, IMG_SIZE // 2 - 8
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=255, width=2)
    d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=255)
    return img


def make_alchemy_silver():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy = IMG_SIZE // 2, IMG_SIZE // 2
    r = IMG_SIZE // 2 - 8
    d.arc([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=255, width=3)
    return img


def make_alchemy_iron():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy, r = IMG_SIZE // 2, IMG_SIZE // 2, 14
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=255, width=2)
    angle = math.radians(45)
    x2 = cx + int(r * 1.8 * math.cos(angle))
    y2 = cy - int(r * 1.8 * math.sin(angle))
    d.line([(cx, cy), (x2, y2)], fill=255, width=2)
    d.line([(x2 - 6, y2), (x2, y2)], fill=255, width=2)
    d.line([(x2, y2), (x2, y2 + 6)], fill=255, width=2)
    return img


# ── Релігійні символи ────────────────────────────────────────────

def make_latin_cross():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx = IMG_SIZE // 2
    lw = random.randint(3, 5)
    d.line([(cx, 6), (cx, IMG_SIZE - 6)], fill=255, width=lw)
    d.line([(cx - 14, 18), (cx + 14, 18)], fill=255, width=lw)
    return img


def make_orthodox_cross():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx = IMG_SIZE // 2
    lw = 3
    # Основний ствол
    d.line([(cx, 6), (cx, IMG_SIZE - 6)], fill=255, width=lw)
    # Верхня коротка планка
    d.line([(cx - 10, 15), (cx + 10, 15)], fill=255, width=lw)
    # Середня довша планка
    d.line([(cx - 18, IMG_SIZE // 2 - 6), (cx + 18, IMG_SIZE // 2 - 6)], fill=255, width=lw)
    # Нижня похила планка (ліва сторона вище, права нижче)
    d.line([(cx - 10, IMG_SIZE - 24), (cx + 10, IMG_SIZE - 12)], fill=255, width=lw)
    return img


def make_star_of_david():
    return make_hexagram()


def make_crescent():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy, r = IMG_SIZE // 2, IMG_SIZE // 2, IMG_SIZE // 2 - 8
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=255, width=3)
    d.ellipse([cx - r + 8, cy - r, cx + r + 8, cy + r], fill=0, outline=0)
    return img


def make_yin_yang():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    
    cx = IMG_SIZE // 2
    cy = IMG_SIZE // 2
    lw = 2  # Line width for the outer boundary
    
    # Core geometric dimensions
    R = IMG_SIZE * 0.4      # Radius of the main outer circle
    r_inner = R / 2         # Radius of the two large inner head/tail loops
    r_dot = R / 6           # Radius of the small inner dots
    
    # 1. Fill the left half with white.
    # In Pillow, 0 degrees is 3 o'clock, 90 is 6 o'clock (bottom), 270 is 12 o'clock (top).
    # Drawing a chord from 90 to 270 fills the left semicircle.
    d.chord([cx - R, cy - R, cx + R, cy + R], 90, 270, fill=255)
    
    # 2. Draw the top white bulge.
    # This centers a white circle halfway up the Y-axis, pushing into the right (black) side.
    d.ellipse([cx - r_inner, cy - R, cx + r_inner, cy], fill=255)
    
    # 3. Draw the bottom black bulge.
    # This centers a black circle halfway down the Y-axis, cutting into the left (white) side.
    # This perfectly creates the central "S" curve without needing complex math.
    d.ellipse([cx - r_inner, cy, cx + r_inner, cy + R], fill=0)
    
    # 4. Draw the top black dot inside the white bulge.
    d.ellipse([cx - r_dot, cy - r_inner - r_dot, cx + r_dot, cy - r_inner + r_dot], fill=0)
    
    # 5. Draw the bottom white dot inside the black bulge.
    d.ellipse([cx - r_dot, cy + r_inner - r_dot, cx + r_dot, cy + r_inner + r_dot], fill=255)
    
    # 6. Draw the outer bounding ring.
    # We do this last to ensure the boundary is a clean, crisp line against the black background,
    # tying the black right half of the symbol together.
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=255, width=lw)
    
    return img


def make_om():
    return make_unicode_symbol("ॐ", 46, font_path="C:/Windows/Fonts/NotoSansDevanagari-Regular.ttf")


def make_hamsa():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx = IMG_SIZE // 2
    # Долоня — прямокутник
    d.rectangle([cx - 14, 20, cx + 14, IMG_SIZE - 10], outline=255, width=2)
    # П'ять пальців
    for i, x in enumerate([cx - 12, cx - 6, cx, cx + 6, cx + 12]):
        h = 14 if i == 2 else 10
        d.rectangle([x - 3, 8, x + 3, 22], outline=255, width=2)
    # Oko
    d.ellipse([cx - 5, 34, cx + 5, 44], outline=255, width=2)
    return img


def make_dharma_wheel():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy, r = IMG_SIZE // 2, IMG_SIZE // 2, IMG_SIZE // 2 - 6
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=255, width=2)
    d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=255)
    for a in range(0, 360, 45):
        x = cx + r * math.cos(math.radians(a))
        y = cy + r * math.sin(math.radians(a))
        d.line([(cx, cy), (x, y)], fill=255, width=2)
    return img


# ── Давньоєгипетські символи ─────────────────────────────────────

def make_ankh():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx = IMG_SIZE // 2
    lw = 3
    r = 10
    d.ellipse([cx - r, 6, cx + r, 6 + r * 2], outline=255, width=lw)
    d.line([(cx, 6 + r * 2), (cx, IMG_SIZE - 6)], fill=255, width=lw)
    d.line([(cx - 14, 6 + r * 2 + 8), (cx + 14, 6 + r * 2 + 8)], fill=255, width=lw)
    return img


def make_eye_of_horus():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    
    cx = IMG_SIZE // 2
    cy = IMG_SIZE // 2
    lw = 2  # Line width
    
    # Core dimensions relative to image size
    r_body = IMG_SIZE * 0.3 
    h_tear = r_body * 0.4 
    w_tear = r_body * 0.1 
    r_pupil = r_body * 0.15 

    # 1. Draw the eyebrow (shallow arc)
    # Changed 'outline' to 'fill' for all arcs
    d.arc([cx - r_body*0.7, cy - r_body*0.9, cx + r_body*0.7, cy - r_body*0.5], start=180, end=360, fill=255, width=lw)

    # 2. Draw the outer eye shape
    d.arc([cx - r_body, cy - r_body*0.5, cx + r_body, cy + r_body*0.5], start=180, end=0, fill=255, width=lw)
    d.arc([cx - r_body, cy - r_body*0.3, cx + r_body, cy + r_body*0.3], start=0, end=180, fill=255, width=lw)

    # 3. Draw the inner eye/pupil (ellipse still uses 'outline')
    d.ellipse([cx - r_pupil, cy - r_pupil, cx + r_pupil, cy + r_pupil], outline=255, width=lw)

    # 4. Draw characteristic lower markings
    tear_top_y = cy + r_body * 0.1 
    tear_bb = [cx - w_tear/2, tear_top_y, cx + w_tear/2, tear_top_y + h_tear]
    d.rectangle(tear_bb, outline=255, width=lw)

    spiral_mark_cx = cx - r_body * 0.2 
    spiral_mark_top_y = cy + r_body * 0.2 
    
    # A) Curve suggesting downward/left sweep
    d.arc([spiral_mark_cx - r_body*0.3, spiral_mark_top_y - r_body*0.3, spiral_mark_cx + r_body*0.3, spiral_mark_top_y + r_body*0.3], start=180, end=270, fill=255, width=lw)
    
    # B) Straight downward line
    d.line([(spiral_mark_cx - r_body*0.3, spiral_mark_top_y), (spiral_mark_cx - r_body*0.3, cy + r_body * 0.6)], fill=255, width=lw)
    
    # C) Curve suggesting inward/upward sweep
    d.arc([spiral_mark_cx - r_body*0.5, cy + r_body*0.4, spiral_mark_cx + r_body*0.1, cy + r_body*0.8], start=270, end=0, fill=255, width=lw)

    return img


def make_djed():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    
    cx = IMG_SIZE // 2
    lw = 2  # Line width
    
    # Core dimensions
    trunk_w = IMG_SIZE * 0.08      # Half-width of the main vertical pillar
    trunk_top = IMG_SIZE * 0.15    # Top Y coordinate
    trunk_bottom = IMG_SIZE * 0.85 # Bottom Y coordinate
    
    # 1. Draw the Base (grounding pedestal)
    base_w = IMG_SIZE * 0.15
    base_h = IMG_SIZE * 0.04
    d.rectangle(
        [cx - base_w, trunk_bottom, cx + base_w, trunk_bottom + base_h], 
        fill=0, outline=255, width=lw
    )
    
    # 2. Draw the Main Trunk (The "Spine")
    # We draw this first so the horizontal bars can be layered on top of it
    d.rectangle(
        [cx - trunk_w, trunk_top, cx + trunk_w, trunk_bottom], 
        fill=0, outline=255, width=lw
    )
    
    # 3. Draw the 4 Horizontal Crossbars (The vertebrae)
    num_bars = 4
    bar_h = IMG_SIZE * 0.04      # Total height of each bar
    bar_spacing = IMG_SIZE * 0.09 # Vertical space between bars
    start_y = trunk_top + IMG_SIZE * 0.05
    
    for i in range(num_bars):
        # Make the upper bars slightly narrower to give a subtle, classic taper
        bar_w = IMG_SIZE * 0.22 - (i * IMG_SIZE * 0.015)
        
        y1 = start_y + (i * bar_spacing)
        y2 = y1 + bar_h
        
        # Drawing with fill=0 ensures the crossbars block out the vertical trunk lines inside them
        d.rectangle(
            [cx - bar_w, y1, cx + bar_w, y2], 
            fill=0, outline=255, width=lw
        )
        
    return img


def make_scarab():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    
    cx = IMG_SIZE // 2
    cy = IMG_SIZE // 2
    lw = 2  # Line width
    
    # Core dimensions relative to image size
    body_w = IMG_SIZE * 0.15
    body_h = IMG_SIZE * 0.25
    head_w = IMG_SIZE * 0.08
    head_h = IMG_SIZE * 0.06
    
    # 1. Draw the Main Body (Carapace)
    d.ellipse([cx - body_w, cy - body_h, cx + body_w, cy + body_h], outline=255, width=lw)
    
    # 2. Draw the Head
    head_y = cy - body_h - head_h * 0.6
    d.ellipse([cx - head_w, head_y - head_h, cx + head_w, head_y + head_h], outline=255, width=lw)
    
    # 3. Draw internal Carapace lines (Creates the distinct beetle look)
    # Horizontal line separating the thorax from the abdomen
    d.line([(cx - body_w, cy - body_h * 0.3), (cx + body_w, cy - body_h * 0.3)], fill=255, width=lw)
    # Vertical line splitting the wing cases
    d.line([(cx, cy - body_h * 0.3), (cx, cy + body_h)], fill=255, width=lw)
    
    # 4. Define the 3 legs on the left side (using jointed segments)
    left_legs = [
        # Front leg (reaches up and forward)
        [(cx - body_w * 0.8, cy - body_h * 0.7), 
         (cx - body_w * 1.8, cy - body_h * 1.2), 
         (cx - body_w * 1.5, cy - body_h * 1.7)],
         
        # Middle leg (reaches straight out and down slightly)
        [(cx - body_w, cy), 
         (cx - body_w * 2.0, cy - IMG_SIZE * 0.02), 
         (cx - body_w * 2.2, cy + IMG_SIZE * 0.06)],
         
        # Back leg (reaches down and back)
        [(cx - body_w * 0.8, cy + body_h * 0.7), 
         (cx - body_w * 1.8, cy + body_h * 1.2), 
         (cx - body_w * 1.5, cy + body_h * 1.7)]
    ]
    
    # 5. Draw the legs and mirror them
    for leg in left_legs:
        # Draw the left leg
        d.line(leg, fill=255, width=lw, joint="curve")
        
        # Calculate the mirrored coordinates for the right leg
        right_leg = []
        for px, py in leg:
            dist_to_center = cx - px
            right_leg.append((cx + dist_to_center, py))
            
        # Draw the right leg
        d.line(right_leg, fill=255, width=lw, joint="curve")
        
    return img


def make_cartouche():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    cx, cy = IMG_SIZE // 2, IMG_SIZE // 2
    d.rounded_rectangle([cx - 16, cy - 22, cx + 16, cy + 22], radius=14, outline=255, width=2)
    d.line([(cx - 20, cy + 22), (cx + 20, cy + 22)], fill=255, width=3)
    return img


def make_wadjet():
    return make_eye_of_horus()


# ── Слов'янські символи ──────────────────────────────────────────

def make_kolovrat():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    
    cx = IMG_SIZE // 2
    cy = IMG_SIZE // 2
    lw = 3  # Thicker line width for a bolder symbol
    
    # Geometric proportions
    r_inner = IMG_SIZE * 0.05    # The small central hub
    r_mid = IMG_SIZE * 0.28      # The length of the straight radiating arms
    flag_length = IMG_SIZE * 0.14 # The length of the bent "spinning" flags
    
    # 1. Draw the central hub
    d.ellipse([cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner], outline=255, width=lw)
    
    # 2. Draw the 8 bent arms
    for i in range(8):
        angle = math.radians(i * 45) # 360 / 8 = 45 degrees
        
        # Calculate where the straight arm starts (on the edge of the hub)
        start_x = cx + r_inner * math.cos(angle)
        start_y = cy + r_inner * math.sin(angle)
        
        # Calculate where the straight arm ends (the bend point)
        mid_x = cx + r_mid * math.cos(angle)
        mid_y = cy + r_mid * math.sin(angle)
        
        # Draw the straight outward ray
        d.line([(start_x, start_y), (mid_x, mid_y)], fill=255, width=lw)
        
        # Calculate the tip of the flag (the 90-degree bend)
        # To make a perpendicular turn, we use (-sin(angle), cos(angle)) 
        end_x = mid_x - flag_length * math.sin(angle)
        end_y = mid_y + flag_length * math.cos(angle)
        
        # Draw the bent portion of the arm
        # We use joint="curve" to make sure the sharp corner joins cleanly
        d.line([(mid_x, mid_y), (end_x, end_y)], fill=255, width=lw, joint="curve")
        
    # 3. Draw the protective outer bounding circle
    # We calculate the absolute furthest point to ensure the circle wraps the arms
    max_radius = math.sqrt(r_mid**2 + flag_length**2) + (IMG_SIZE * 0.04)
    d.ellipse([cx - max_radius, cy - max_radius, cx + max_radius, cy + max_radius], outline=255, width=lw)
    
    return img


def make_triglav():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    
    cx = IMG_SIZE // 2
    cy = IMG_SIZE // 2
    lw = 1  # Line width
    
    # Radius of the individual inner loops
    r = IMG_SIZE * 0.25
    # Distance from the center of the image to the center of each loop
    offset = IMG_SIZE * 0.15
    
    # Calculate the centers of the three loops (equilateral triangle)
    # 1. Top loop
    c1_x, c1_y = cx, cy - offset
    
    # 2. Bottom right loop (offset by cos(30) and sin(30))
    c2_x = cx + offset * math.cos(math.radians(30))
    c2_y = cy + offset * math.sin(math.radians(30))
    
    # 3. Bottom left loop
    c3_x = cx - offset * math.cos(math.radians(30))
    c3_y = cy + offset * math.sin(math.radians(30))
    
    # Helper to draw a circle given its center and radius
    def draw_circle(x, y, radius):
        d.ellipse([x - radius, y - radius, x + radius, y + radius], outline=255, width=lw)
    
    # Draw the three intersecting loops to form the knot
    draw_circle(c1_x, c1_y, r)
    draw_circle(c2_x, c2_y, r)
    draw_circle(c3_x, c3_y, r)
    
    # Draw the outer binding circle (common in Slavic amulets)
    outer_r = r + offset
    draw_circle(cx, cy, outer_r)
    
    return img


def make_lada():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    
    cx = IMG_SIZE // 2
    cy = IMG_SIZE // 2
    lw = 2  # Line width
    
    # R is the distance from the center to the outermost tips of the star
    R = IMG_SIZE * 0.35
    # r_minor is the half-width (thickness) of the elongated ovals
    r_minor = IMG_SIZE * 0.12
    
    # 1. Draw the Rhombus (Square turned by 45 degrees)
    rhombus_pts = [
        (cx, cy - R),       # Top tip
        (cx + R, cy),       # Right tip
        (cx, cy + R),       # Bottom tip
        (cx - R, cy),       # Left tip
        (cx, cy - R)        # Close the loop back at the top
    ]
    d.line(rhombus_pts, fill=255, width=lw, joint="curve")
    
    # 2. Draw the Vertical Oval
    # Bounding box is narrow on the X-axis, tall on the Y-axis
    d.ellipse([cx - r_minor, cy - R, cx + r_minor, cy + R], outline=255, width=lw)
    
    # 3. Draw the Horizontal Oval
    # Bounding box is wide on the X-axis, narrow on the Y-axis
    d.ellipse([cx - R, cy - r_minor, cx + R, cy + r_minor], outline=255, width=lw)
    
    # 4. Draw the protective outer bounding ring (commonly found on amulets)
    outer_r = R + IMG_SIZE * 0.08
    d.ellipse([cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r], outline=255, width=lw)
    
    return img


def make_perun_flower():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    
    # Create a separate layer for the petals so we can clip them
    petal_layer = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    p_draw = ImageDraw.Draw(petal_layer)
    
    cx = IMG_SIZE // 2
    cy = IMG_SIZE // 2
    lw = 2  # Line width
    r = IMG_SIZE * 0.35  # Radius of the main circle and the overlapping circles
    
    # 1. Draw the 6 intersecting circles (the petals)
    for i in range(6):
        angle = math.radians(i * 60)
        # Calculate the center of each outer circle
        x = cx + r * math.cos(angle)
        y = cy + r * math.sin(angle)
        
        # Draw the circle
        p_draw.ellipse([x - r, y - r, x + r, y + r], outline=255, width=lw)
        
    # 2. Create a circular mask to hide the lines that extend outside the boundary
    mask = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    m_draw = ImageDraw.Draw(mask)
    # Fill a white circle in the middle to act as the visibility mask
    m_draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    
    # 3. Paste the petals onto the main image, applying the circular mask
    img.paste(petal_layer, (0, 0), mask)
    
    # 4. Draw the outer bounding circle directly on the main image
    main_draw = ImageDraw.Draw(img)
    main_draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=255, width=lw)
    
    return img


def make_svetovid():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    
    cx = IMG_SIZE // 2
    cy = IMG_SIZE // 2
    lw = 2  # Line width
    
    # Radius of the 4 directional loops
    r = IMG_SIZE * 0.22
    # Distance from center to the center of each loop
    offset = IMG_SIZE * 0.18
    
    # 1. Draw the four intersecting loops (representing the 4 heads / cardinal directions)
    for i in range(4):
        # 0, 90, 180, 270 degrees
        angle = math.radians(i * 90)
        x = cx + offset * math.cos(angle)
        y = cy + offset * math.sin(angle)
        
        # Draw the circle for each direction
        d.ellipse([x - r, y - r, x + r, y + r], outline=255, width=lw)
    
    # 2. Draw a central diamond connecting the centers of the 4 loops
    # This represents the central wooden pillar of Svetovid idols (like the Zbruch idol)
    diamond_points = [
        (cx, cy - offset), # North
        (cx + offset, cy), # East
        (cx, cy + offset), # South
        (cx - offset, cy)  # West
    ]
    # We draw lines between the points to form an open polygon
    diamond_points.append(diamond_points[0]) # Close the loop
    d.line(diamond_points, fill=255, width=lw, joint="curve")
    
    # 3. Draw an outer boundary circle
    # The radius needs to encompass the outer edge of the directional loops
    outer_r = r + offset + (IMG_SIZE * 0.02)
    d.ellipse([cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r], outline=255, width=lw)
    
    return img


def make_molvinets():
    img = Image.new("L", (IMG_SIZE, IMG_SIZE), 0)
    d = ImageDraw.Draw(img)
    
    cx = IMG_SIZE // 2
    cy = IMG_SIZE // 2
    lw = 2  # Line width
    
    # Define the base radiuses for the geometric proportions
    r_outer = IMG_SIZE * 0.38
    r_mid = IMG_SIZE * 0.22
    r_inner = IMG_SIZE * 0.08
    
    # 1. Draw the 8 interlocking folded rays
    for i in range(8):
        angle = math.radians(i * 45)
        
        # Define the local coordinates for a single folded ray pointing Right (+X)
        # This creates the signature "folded arrowhead" look of the Molvinets
        local_pts = [
            (r_inner, r_inner * 0.6),           # Base top
            (r_mid, r_inner * 0.6),             # Mid straight
            (r_outer, r_mid * 0.5),             # Outer top fold
            (r_outer + IMG_SIZE * 0.05, 0),     # Extreme tip
            (r_outer, -r_mid * 0.5),            # Outer bottom fold
            (r_mid, -r_inner * 0.6),            # Mid straight bottom
            (r_inner, -r_inner * 0.6),          # Base bottom
            (r_inner * 1.5, 0)                  # Inner indent to create the knot effect
        ]
        
        # Rotate the local points to the current angle and translate to center
        rotated_pts = []
        for x, y in local_pts:
            rx = cx + x * math.cos(angle) - y * math.sin(angle)
            ry = cy + x * math.sin(angle) + y * math.cos(angle)
            rotated_pts.append((rx, ry))
            
        # Close the polygon loop so the line drawing connects end-to-end
        rotated_pts.append(rotated_pts[0])
        
        # Draw the folded ray
        d.line(rotated_pts, fill=255, width=lw, joint="curve")
        
    # 2. Draw the central binding ring
    # This ties the 8 internal rays together into a solid knot
    d.ellipse([cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner], outline=255, width=lw)
    
    # 3. Draw the protective outer bounding circle
    outer_ring = r_outer + IMG_SIZE * 0.09
    d.ellipse([cx - outer_ring, cy - outer_ring, cx + outer_ring, cy + outer_ring], outline=255, width=lw)
    
    return img


def augment_manual_symbols():
    print("\nАугментуємо ручні символи...")
    total = 0

    for name in MANUAL_SYMBOLS:
        class_dir = os.path.join(OUTPUT_DIR, name)

        if not os.path.exists(class_dir):
            print(f"  ПРОПУЩЕНО {name} — папка не існує")
            continue

        original_files = [
            f for f in os.listdir(class_dir)
            if f.lower().endswith((".png", ".jpg", ".jpeg"))
        ]

        if len(original_files) == 0:
            print(f"  ПРОПУЩЕНО {name} — немає зображень")
            continue

        print(f"  {name}: {len(original_files)} оригіналів...")

        # Зберігаємо оригінали окремо щоб не перезаписати
        originals = []
        for fname in original_files:
            path = os.path.join(class_dir, fname)
            try:
                img = draw_symbol_from_file(path)
                if img is not None:
                    originals.append(img)
                else:
                    print(f"    Пропущено {fname} — порожнє зображення")
            except Exception as e:
                print(f"    Помилка з {fname}: {e}")

        if not originals:
            print(f"    ПРОПУЩЕНО {name} — всі зображення порожні")
            continue

        # Видаляємо старі файли
        for fname in original_files:
            os.remove(os.path.join(class_dir, fname))

        # Генеруємо варіації — рівномірно з кожного оригіналу
        variations_per_image = 400 // len(originals)
        count = 0
        for img in originals:
            for _ in range(variations_per_image):
                aug = augment(img)
                Image.fromarray(aug).save(
                    os.path.join(class_dir, f"{count:04d}.png")
                )
                count += 1

        # Якщо не вистачає до VARIATIONS — добираємо з першого оригіналу
        while count < 400:
            aug = augment(originals[0])
            Image.fromarray(aug).save(
                os.path.join(class_dir, f"{count:04d}.png")
            )
            count += 1

        total += count
        print(f"    Згенеровано {count} варіацій")

    print(f"\nГотово! Аугментовано {total} зображень для ручних символів.")

def cleanup_dataset():
    print("\nПеревіряємо якість датасету...")
    removed = 0
    too_empty = 0
    too_thick = 0
    removed_per_folder = {}

    for class_name in os.listdir(OUTPUT_DIR):
        class_dir = os.path.join(OUTPUT_DIR, class_name)
        if not os.path.isdir(class_dir):
            continue

        folder_removed = 0
        files = [f for f in os.listdir(class_dir) if f.endswith(".png")]
        for fname in files:
            path = os.path.join(class_dir, fname)
            try:
                arr = np.array(Image.open(path).convert("L"), dtype=np.float32)
                ratio = (arr > 30).mean()

                # Занадто порожнє — менше 1.5% білих пікселів
                if ratio < 0.005:
                    os.remove(path)
                    removed += 1
                    too_empty += 1
                    folder_removed += 1

                # Занадто товсте — більше 55% білих пікселів
                elif ratio > 0.55:
                    os.remove(path)
                    removed += 1
                    too_thick += 1
                    folder_removed += 1

            except Exception:
                os.remove(path)
                removed += 1
                folder_removed += 1

        if folder_removed > 0:
            removed_per_folder[class_name] = folder_removed

    print(f"Видалено {removed} поганих зображень")
    print(f"  Порожніх: {too_empty}")
    print(f"  Задублених: {too_thick}")
    if removed_per_folder:
        print("Видалено з кожної папки:")
        for folder, count in removed_per_folder.items():
            print(f"  {folder}: {count}")

def regenerate_classes(class_names, variations=400):
    print("\nПерегенеровуємо проблемні класи...")
    for name in class_names:
        class_dir = os.path.join(OUTPUT_DIR, name)
        

        if name in GENERATED_SYMBOLS:
            if os.path.exists(class_dir):
                for f in os.listdir(class_dir):
                    if f.endswith(".png"):
                        os.remove(os.path.join(class_dir, f))
            print(f"  {name}...")
            base = GENERATED_SYMBOLS[name]()
            save_variations(base, name, count=variations)
        elif name in RUNE_SYMBOLS:
            if os.path.exists(class_dir):
                for f in os.listdir(class_dir):
                    if f.endswith(".png"):
                        os.remove(os.path.join(class_dir, f))
            print(f"  {name}...")
            base = make_rune_symbol(RUNE_SYMBOLS[name])
            save_variations(base, name, count=variations)
        elif name in MANUAL_SYMBOLS:
            print(f"  {name} (ручний)...")
            # Для ручних беремо оригінали і робимо більше варіацій
            original_files = [
                f for f in os.listdir(class_dir)
                if f.lower().endswith((".png", ".jpg", ".jpeg"))
            ]
            originals = []
            for fname in original_files:
                path = os.path.join(class_dir, fname)
                try:
                    img = draw_symbol_from_file(path)
                    if img is not None:
                        originals.append(img)
                except Exception as e:
                    print(f"    Помилка з {fname}: {e}")
            if not originals:
                print(f"    Немає оригіналів!")
                continue
            for fname in original_files:
                os.remove(os.path.join(class_dir, fname))
            count = 0
            vpi = variations // len(originals)
            for img in originals:
                for _ in range(vpi):
                    aug = augment(img)
                    Image.fromarray(aug).save(
                        os.path.join(class_dir, f"{count:04d}.png")
                    )
                    count += 1
            while count < variations:
                aug = augment(originals[0])
                Image.fromarray(aug).save(
                    os.path.join(class_dir, f"{count:04d}.png")
                )
                count += 1

    print("Готово! Тепер запускаємо cleanup...")
    cleanup_dataset()


# ── Головна функція генерації ─────────────────────────────────────

GENERATED_SYMBOLS = {
    # Геометричні
    "geometric_circle": make_circle,
    "geometric_square": make_square,
    "geometric_diamond": make_diamond,
    "geometric_pentagon": make_pentagon,
    "geometric_hexagon": make_hexagon,
    "geometric_spiral": make_spiral,
    "geometric_infinity": make_infinity,
    "geometric_cross": make_cross,
    "geometric_arrow": make_arrow,
    # Окультні
    "occult_pentagram": make_pentagram,
    "occult_pentacle": make_pentacle,
    "occult_all_seeing_eye": make_all_seeing_eye,
    "occult_chaos_star": make_chaos_star,
    # Алхімічні
    "alchemy_fire": make_alchemy_fire,
    "alchemy_water": make_alchemy_water,
    "alchemy_earth": make_alchemy_earth,
    "alchemy_air": make_alchemy_air,
    "alchemy_sulfur": make_alchemy_sulfur,
    "alchemy_salt": make_alchemy_salt,
    "alchemy_mercury": make_alchemy_mercury,
    "alchemy_gold": make_alchemy_gold,
    "alchemy_silver": make_alchemy_silver,
    "alchemy_iron": make_alchemy_iron,
    # Релігійні
    "religious_latin_cross": make_latin_cross,
    "religious_orthodox_cross": make_orthodox_cross,
    "religious_star_of_david": make_star_of_david,
    "religious_crescent": make_crescent,
    "religious_om": make_om,
    "religious_dharma_wheel": make_dharma_wheel,
    "religious_yin_yang": make_yin_yang,
    # Давньоєгипетські
    "egyptian_ankh": make_ankh,
    "egyptian_djed": make_djed,
    "egyptian_scarab": make_scarab,
    "egyptian_cartouche": make_cartouche,
    # Слов'янські
    "slavic_kolovrat": make_kolovrat,
    "slavic_triglav": make_triglav,
    "slavic_lada": make_lada,
    "slavic_perun_flower": make_perun_flower,
    "slavic_svetovid": make_svetovid,
    "slavic_molvinets": make_molvinets,
}

# Символи які треба додати вручну (демонічні сигіли)
MANUAL_SYMBOLS = [
    "demonic_lucifer", "demonic_lilith", "demonic_leviathan",
    "demonic_baal", "demonic_astaroth", "demonic_beelzebub",
    "demonic_asmodeus", "demonic_moloch", "demonic_samael",
    "demonic_amaymon", "demonic_satan_seal","egyptian_eye_of_horus"
]


def generate_all():
    print("Генеруємо символи...")
    total = 0

    for name, fn in GENERATED_SYMBOLS.items():
        print(f"  {name}...")
        base = fn()
        save_variations(base, name)
        total += VARIATIONS

    for name, char in ZODIAC_SYMBOLS.items():
        print(f"  {name} ({char})...")
        base = make_unicode_symbol(char)
        save_variations(base, name)
        total += VARIATIONS

    for name, char in RUNE_SYMBOLS.items():
        print(f"  {name} ({char})...")
        base = make_rune_symbol(char)
        save_variations(base, name)
        total += VARIATIONS

    print(f"\nГотово! Згенеровано {total} зображень для "
          f"{len(GENERATED_SYMBOLS) + len(ZODIAC_SYMBOLS) + len(RUNE_SYMBOLS)} класів.")
    print(f"\nСимволи що потребують ручного додавання ({len(MANUAL_SYMBOLS)} класів):")
    print("Створи папки і додай по 50+ зображень кожного:")
    for name in MANUAL_SYMBOLS:
        manual_dir = os.path.join(OUTPUT_DIR, name)
        os.makedirs(manual_dir, exist_ok=True)
        print(f"  dataset/images/{name}/")
    
    augment_manual_symbols()
    cleanup_dataset()


if __name__ == "__main__":
    #generate_all()
    #augment_manual_symbols()
    #cleanup_dataset()
     regenerate_classes([
         "religious_orthodox_cross"
    #     "geometric_spiral",
    #     "slavic_molvinets",
    #     "demonic_astaroth",
    #     "demonic_satan_seal",
    #     "demonic_amaymon",
    #     "demonic_asmodeus",
    #     "demonic_baal",
    #     "demonic_leviathan",
    #     "demonic_lucifer",
    #     "demonic_samael",
     ], variations=350)