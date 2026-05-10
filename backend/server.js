require("dotenv").config();
const express = require("express");
const cors = require("cors");
const mongoose = require("mongoose");

const symbolRoutes = require("./routes/symbols");
const predictRoutes = require("./routes/predict");
const historyRoutes = require("./routes/history");

const app = express();

app.use(cors());
app.use(express.json());

mongoose
  .connect(process.env.MONGODB_URI)
  .then(() => console.log("MongoDB connected"))
  .catch((err) => console.error("MongoDB error:", err));

app.use("/api/symbols", symbolRoutes);
app.use("/api/predict", predictRoutes);
app.use("/api/history", historyRoutes);

app.get("/health", (req, res) => {
  res.json({ status: "ok", service: "backend" });
});

const PORT = process.env.PORT || 5000;
app.listen(PORT, () => console.log(`Backend running on port ${PORT}`));