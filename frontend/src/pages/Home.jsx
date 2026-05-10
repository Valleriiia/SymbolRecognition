import { useState, useRef } from "react";
import { useNavigate } from "react-router-dom";
import CanvasDrawer from "../components/CanvasDrawer";
import { predictFromFile, predictFromCanvas } from "../api";
import "./Home.css";

export default function Home() {
  const [mode, setMode] = useState("upload"); // "upload" | "canvas"
  const [dragOver, setDragOver] = useState(false);
  const [preview, setPreview] = useState(null);
  const [selectedFile, setSelectedFile] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const fileInputRef = useRef(null);
  const navigate = useNavigate();

  const handleFile = (file) => {
  if (!file || !file.type.startsWith("image/")) {
    setError("Будь ласка, завантажте зображення");
    return;
  }
  if (file.size > 10 * 1024 * 1024) {
    setError("Файл занадто великий. Максимум 10 МБ");
    return;
  }
  setError(null);
  setSelectedFile(file);
  setPreview(URL.createObjectURL(file));
};

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    handleFile(e.dataTransfer.files[0]);
  };

  const handleUploadRecognize = async () => {
    if (!selectedFile) return;
    setIsLoading(true);
    setError(null);
    try {
      const res = await predictFromFile(selectedFile);
      navigate("/result", { state: { result: res.data } });
    } catch (err) {
      setError("Помилка розпізнавання. Перевір чи запущений ML сервіс.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleCanvasRecognize = async (blob) => {
    setError(null);
    try {
      const res = await predictFromCanvas(blob);
      navigate("/result", { state: { result: res.data } });
    } catch (err) {
      setError("Помилка розпізнавання. Перевір чи запущений ML сервіс.");
    }
  };

  return (
    <div className="page">
      <h1 className="page-title">Розпізнавання символів</h1>
      <p className="page-subtitle">
        Завантажте зображення або намалюйте символ — система визначить його назву,
        категорію та надасть історичну довідку
      </p>

      <div className="mode-tabs">
        <button
          className={`mode-tab ${mode === "upload" ? "active" : ""}`}
          onClick={() => setMode("upload")}
        >
          Завантажити фото
        </button>
        <button
          className={`mode-tab ${mode === "canvas" ? "active" : ""}`}
          onClick={() => setMode("canvas")}
        >
          Намалювати
        </button>
      </div>

      <div className="card mode-content">
        {mode === "upload" ? (
          <div className="upload-section">
            <div
              className={`dropzone ${dragOver ? "drag-over" : ""} ${preview ? "has-preview" : ""}`}
              onClick={() => fileInputRef.current.click()}
              onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
              onDragLeave={() => setDragOver(false)}
              onDrop={handleDrop}
            >
              {preview ? (
                <img src={preview} alt="preview" className="preview-img" />
              ) : (
                <div className="dropzone-hint">
                  <span className="dropzone-icon">↑</span>
                  <p>Клікніть або перетягніть зображення сюди</p>
                  <span className="dropzone-formats">PNG, JPG, WEBP</span>
                </div>
              )}
            </div>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              style={{ display: "none" }}
              onChange={(e) => handleFile(e.target.files[0])}
            />
            {preview && (
              <div className="upload-actions">
                <button
                  className="btn-secondary"
                  onClick={() => { setPreview(null); setSelectedFile(null); }}
                >
                  Змінити
                </button>
                <button
                  className="btn-primary"
                  onClick={handleUploadRecognize}
                  disabled={isLoading}
                >
                  {isLoading ? "Розпізнаю..." : "Розпізнати"}
                </button>
              </div>
            )}
          </div>
        ) : (
          <CanvasDrawer onResult={handleCanvasRecognize} />
        )}
      </div>

      {error && <p className="error-msg">{error}</p>}
    </div>
  );
}