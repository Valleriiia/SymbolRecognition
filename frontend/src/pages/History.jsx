import { useEffect, useState } from "react";
import { getHistory, deleteHistory } from "../api";
import "./History.css";

const categoryLabels = {
  occult: "Окультні",
  runes: "Руни",
  ancient_egyptian: "Давньоєгипетські",
  zodiac: "Знаки зодіаку",
  alchemy: "Алхімічні",
  geometric: "Геометричні",
  religious: "Релігійні",
};

export default function History() {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getHistory()
      .then((res) => setHistory(res.data))
      .catch(() => setHistory([]))
      .finally(() => setLoading(false));
  }, []);

  const handleDelete = async (id) => {
    await deleteHistory(id);
    setHistory((prev) => prev.filter((item) => item._id !== id));
  };

  const formatDate = (dateStr) => {
    return new Date(dateStr).toLocaleString("uk-UA", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  return (
    <div className="page">
      <h1 className="page-title">Історія запитів</h1>

      {loading ? (
        <p className="loading-text">Завантаження...</p>
      ) : history.length === 0 ? (
        <p className="loading-text">Історія порожня</p>
      ) : (
        <div className="history-list">
          {history.map((item) => (
            <div key={item._id} className="card history-item">
              <div className="history-main">
                <div>
                  <h3 className="history-name">{item.symbolName}</h3>
                  <div className="history-meta">
                    <span className="symbol-cat-badge">
                      {categoryLabels[item.category] ?? item.category}
                    </span>
                    <span className="history-source">
                      {item.source === "canvas" ? "намальовано" : "фото"}
                    </span>
                    <span className="history-date">
                      {formatDate(item.createdAt)}
                    </span>
                  </div>
                </div>
                <div className="history-right">
                  <span className="history-confidence">
                    {(item.confidence * 100).toFixed(1)}%
                  </span>
                  <button
                    className="btn-delete"
                    onClick={() => handleDelete(item._id)}
                  >
                    ✕
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}