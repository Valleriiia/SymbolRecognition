const mongoose = require("mongoose");

const symbolSchema = new mongoose.Schema({
  id: { type: String, required: true, unique: true },
  name: { type: String, required: true },
  category: { type: String, required: true },
  description: { type: String },
  origin: { type: String },
  historicalContext: { type: String },
  aliases: [String],
  imageUrl: { type: String },
});

module.exports = mongoose.model("Symbol", symbolSchema);