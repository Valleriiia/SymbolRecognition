const express = require("express");
const router = express.Router();
const Symbol = require("../db/Symbol");

// Всі символи (з фільтром по категорії)
router.get("/", async (req, res) => {
  try {
    const filter = {};
    if (req.query.category) filter.category = req.query.category;

    const symbols = await Symbol.find(filter).select("-__v");
    res.json(symbols);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// Один символ по id
router.get("/:id", async (req, res) => {
  try {
    const symbol = await Symbol.findOne({ id: req.params.id });
    if (!symbol) return res.status(404).json({ error: "Symbol not found" });
    res.json(symbol);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// Всі унікальні категорії
router.get("/meta/categories", async (req, res) => {
  try {
    const categories = await Symbol.distinct("category");
    res.json(categories);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

module.exports = router;