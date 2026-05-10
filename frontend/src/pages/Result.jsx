import { useLocation, useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import { getSymbol } from "../api";
import "./Result.css";

export default function Result() {
  const location = useLocation();
  const navigate = useNavigate();
  const result = location.state?.result;
  const [symbolInfo, setSymbolInfo] = useState(undefined);

  useEffect(() => {
    if (!result) return;
    getSymbol(result.prediction.symbol_id)
      .then((res) => setSymbolInfo(res.data))
      .catch(() => setSymbolInfo(null));
  }, [result]);

  if (!result) {
    return (
      <div className="page">
        <p className="no-result">Немає результату. Спочатку розпізнайте символ.</p>
        <button className="btn-primary" onClick={() => navigate("/")}>
          На головну
        </button>
      </div>
    );
  }

  const { prediction, top5 } = result;

  const categoryLabels = {
    occult: "Окультні символи",
    runes: "Руни",
    ancient_egyptian: "Давньоєгипетські",
    zodiac: "Знаки зодіаку",
    alchemy: "Алхімічні символи",
    geometric: "Геометричні",
    religious: "Релігійні",
  };

  return (
    <div className="page">
      <button className="btn-back" onClick={() => navigate("/")}>
        ← Назад
      </button>

      <h1 className="page-title">Результат розпізнавання</h1>

      <div className="result-grid">
        <div className="card result-main">
          <div className="result-header">
            <div>
              <h2 className="result-name">{prediction.name}</h2>
              <span className="result-category">
                {categoryLabels[prediction.category] ?? prediction.category}
              </span>
            </div>
            { prediction.symbol_id !== "unknown" && (<div className="confidence-block">
              <span className="confidence-value">
                {(prediction.confidence * 100).toFixed(1)}%
              </span>
              <span className="confidence-label">впевненість</span>
            </div>)}
          </div>

          {prediction.symbol_id === "unknown" ? (
            <div className="detail-block">
              <p style={{ color: "#888" }}>
                Символ не вдалось розпізнати з достатньою впевненістю.
                Спробуйте завантажити чіткіше зображення або намалювати символ заново.
              </p>
            </div>
          ) : (
            <>

              <div className="confidence-bar-wrapper">
            <div
              className="confidence-bar"
              style={{ width: `${prediction.confidence * 100}%` }}
            />
          </div>
              {symbolInfo === undefined && <p className="loading-text">Завантажую інформацію...</p>}

              {symbolInfo && (
                <div className="symbol-details">
                  {symbolInfo.description && (
                    <div className="detail-block">
                      <h3>Опис</h3>
                      <p>{symbolInfo.description}</p>
                    </div>
                  )}
                  {symbolInfo.origin && (
                    <div className="detail-block">
                      <h3>Походження</h3>
                      <p>{symbolInfo.origin}</p>
                    </div>
                  )}
                  {symbolInfo.historicalContext && (
                    <div className="detail-block">
                      <h3>Історичний контекст</h3>
                      <p>{symbolInfo.historicalContext}</p>
                    </div>
                  )}
                  {symbolInfo.aliases?.length > 0 && (
                    <div className="detail-block">
                      <h3>Також відомий як</h3>
                      <div className="aliases">
                        {symbolInfo.aliases.map((a) => (
                          <span key={a} className="alias-tag">{a}</span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </div>


        <div className="card top5-card">
          <h3 className="top5-title">Інші варіанти</h3>
          <div className="top5-list">
            {top5.map((item, i) => (
              <div key={item.symbol_id} className={`top5-item ${i === 0 ? "top5-first" : ""}`}>
                <div className="top5-info">
                  <span className="top5-name">{item.name}</span>
                  <span className="top5-cat">
                    {categoryLabels[item.category] ?? item.category}
                  </span>
                </div>
                <div className="top5-right">
                  <div className="top5-bar-wrapper">
                    <div
                      className="top5-bar"
                      style={{ width: `${item.confidence * 100}%` }}
                    />
                  </div>
                  <span className="top5-pct">
                    {(item.confidence * 100).toFixed(1)}%
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}