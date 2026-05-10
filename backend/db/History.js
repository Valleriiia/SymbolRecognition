const mongoose = require("mongoose");

const historySchema = new mongoose.Schema(
  {
    symbolId: { type: String },
    symbolName: { type: String },
    category: { type: String },
    confidence: { type: Number },
    source: { type: String, enum: ["upload", "canvas"] },
    imagePath: { type: String },
    top5: [
      {
        symbol_id: String,
        name: String,
        category: String,
        confidence: Number,
      },
    ],
  },
  { timestamps: true }
);

module.exports = mongoose.model("History", historySchema);