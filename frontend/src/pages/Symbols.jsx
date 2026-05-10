import { useEffect, useState } from "react";
import { getSymbols, getCategories } from "../api";
import "./Symbols.css";

const categoryLabels = {
  occult: "Окультні",
  runes: "Руни",
  ancient_egyptian: "Давньоєгипетські",
  zodiac: "Знаки зодіаку",
  alchemy: "Алхімічні",
  geometric: "Геометричні",
  religious: "Релігійні",
};

export default function Symbols() {
  const [symbols, setSymbols] = useState([]);
  const [categories, setCategories] = useState([]);
  const [activeCategory, setActiveCategory] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getCategories()
      .then((res) => setCategories(res.data))
      .catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    getSymbols(activeCategory)
      .then((res) => setSymbols(res.data))
      .catch(() => setSymbols([]))
      .finally(() => setLoading(false));
  }, [activeCategory]);

  const filtered = symbols.filter((s) =>
    s.name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="page">
      <h1 className="page-title">Каталог символів</h1>

      <div className="symbols-controls">
        <input
          className="search-input"
          type="text"
          placeholder="Пошук за назвою..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <div className="category-filters">
          <button
            className={`filter-btn ${activeCategory === "" ? "active" : ""}`}
            onClick={() => setActiveCategory("")}
          >
            Всі
          </button>
          {categories.map((cat) => (
            <button
              key={cat}
              className={`filter-btn ${activeCategory === cat ? "active" : ""}`}
              onClick={() => setActiveCategory(cat)}
            >
              {categoryLabels[cat] ?? cat}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <p className="loading-text">Завантаження...</p>
      ) : filtered.length === 0 ? (
        <p className="loading-text">Символів не знайдено</p>
      ) : (
        <div className="symbols-grid">
          {filtered.map((symbol) => (
            <div key={symbol.id} className="card symbol-card">
              <div className="symbol-card-header">
                <span className="symbol-cat-badge">
                  {categoryLabels[symbol.category] ?? symbol.category}
                </span>
              </div>
              <h3 className="symbol-card-name">{symbol.name}</h3>
              {symbol.aliases?.length > 0 && (
                <p className="symbol-card-aliases">
                  {symbol.aliases.slice(0, 2).join(", ")}
                </p>
              )}
              {symbol.description && (
                <p className="symbol-card-desc">
                  {symbol.description.slice(0, 120)}
                  {symbol.description.length > 120 ? "..." : ""}
                </p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}