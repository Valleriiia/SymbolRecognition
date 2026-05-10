const express = require("express");
const router = express.Router();
const multer = require("multer");
const axios = require("axios");
const FormData = require("form-data");
const fs = require("fs");
const path = require("path");
const History = require("../db/History");
const Symbol = require("../db/Symbol");

const storage = multer.diskStorage({
  destination: "uploads/",
  filename: (req, file, cb) => {
    let ext = path.extname(file.originalname);
    if (!ext) {
      const mimeToExt = {
        "image/png": ".png",
        "image/jpeg": ".jpg",
        "image/webp": ".webp",
        "image/bmp": ".bmp",
      };
      ext = mimeToExt[file.mimetype] || ".png";
    }
    cb(null, `${Date.now()}${ext}`);
  },
});

const upload = multer({ 
  storage,
  limits: { fileSize: 10 * 1024 * 1024 }, // 10 МБ
  fileFilter: (req, file, cb) => {
    const allowed = ["image/jpeg", "image/png", "image/webp", "image/bmp"];
    if (allowed.includes(file.mimetype)) {
      cb(null, true);
    } else {
      cb(new Error("Файл повинен бути зображенням"));
    }
  }
});

async function enrichResult(result) {
  const prediction = result.prediction;
  const symbol = await Symbol.findOne({ id: prediction.symbol_id });
  
  if (symbol) {
    prediction.name = symbol.name;
    prediction.category = symbol.category;
  }

  for (const item of result.top5) {
    const s = await Symbol.findOne({ id: item.symbol_id });
    if (s) {
      item.name = s.name;
      item.category = s.category;
    }
  }
  return result;
}

async function sendToML(filePath, endpoint) {
  console.log("Sending file:", filePath);
  console.log("File exists:", fs.existsSync(filePath));
  
  const form = new FormData();
  form.append("file", fs.createReadStream(filePath));

  try {
    const response = await axios.post(
      `${process.env.ML_SERVICE_URL}/${endpoint}`,
      form,
      { headers: form.getHeaders() }
    );
    return response.data;
  } catch (err) {
    console.log("ML error status:", err.response?.status);
    console.log("ML error data:", err.response?.data);
    throw err;
  }
}

// Розпізнавання з файлу
router.post("/upload", upload.single("image"), async (req, res) => {
  if (!req.file) return res.status(400).json({ error: "No file uploaded" });

  try {
    const result = await enrichResult(await sendToML(req.file.path, "predict"));

    await History.create({
      symbolId: result.prediction.symbol_id,
      symbolName: result.prediction.name,
      category: result.prediction.category,
      confidence: result.prediction.confidence,
      source: "upload",
      imagePath: req.file.path,
      top5: result.top5,
    });

    res.json(result);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// Розпізнавання з canvas
router.post("/canvas", upload.single("image"), async (req, res) => {
  if (!req.file) return res.status(400).json({ error: "No file" });

  try {
    const result = await enrichResult(await sendToML(req.file.path, "predict-canvas"));

    await History.create({
      symbolId: result.prediction.symbol_id,
      symbolName: result.prediction.name,
      category: result.prediction.category,
      confidence: result.prediction.confidence,
      source: "canvas",
      imagePath: req.file.path,
      top5: result.top5,
    });

    res.json(result);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

router.use((err, req, res, next) => {
  if (err.code === "LIMIT_FILE_SIZE") {
    return res.status(400).json({ error: "Файл занадто великий. Максимум 10 МБ" });
  }
  res.status(400).json({ error: err.message });
});

module.exports = router;