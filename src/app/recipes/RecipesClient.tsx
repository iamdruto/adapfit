"use client";

import { useState } from "react";

interface Props {
  initialRecipes: Array<Record<string, unknown>>;
}

export default function RecipesClient({ initialRecipes }: Props) {
  const [scraping, setScraping] = useState(false);
  const [scrapeMsg, setScrapeMsg] = useState<string | null>(null);

  async function scrape() {
    setScraping(true);
    setScrapeMsg(null);
    try {
      const res = await fetch("/api/recipes/scrape", { method: "POST" });
      const data = await res.json();
      setScrapeMsg(data.message || `Scraped ${data.count} recipes`);
    } catch {
      setScrapeMsg("Scraping failed");
    } finally {
      setScraping(false);
    }
  }

  return (
    <div>
      <div className="flex gap-8 mb-16">
        <button className="btn btn-secondary" onClick={scrape} disabled={scraping}>
          {scraping ? (
            <><span className="spinner" style={{ width: 12, height: 12 }} /> Scraping...</>
          ) : "Scrape New Recipes"}
        </button>
        {scrapeMsg && <span className="text-sm text-dim" style={{ alignSelf: "center" }}>{scrapeMsg}</span>}
      </div>

      <div className="card-grid">
        {initialRecipes.map((recipe) => {
          const ingredients = recipe.ingredients as string[] || [];
          return (
            <div key={recipe.id as number} className="card recipe-card">
              {recipe.image_url ? (
                <img src={recipe.image_url as string} alt="" className="recipe-img" loading="lazy" />
              ) : (
                <div className="recipe-img" style={{ background: "var(--surface)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 12, color: "var(--text-dimmer)" }}>
                  No image
                </div>
              )}
              <div className="recipe-body">
                <div className="exercise-name">{recipe.title as string}</div>
                <div className="exercise-meta">
                  {recipe.total_time_min ? <span className="badge">{String(recipe.total_time_min)} min</span> : null}
                  {recipe.ingredient_count ? <span className="badge">{String(recipe.ingredient_count)} ing.</span> : null}
                  {recipe.calories ? <span className="badge badge-accent">{String(recipe.calories)} cal</span> : null}
                </div>
                {recipe.source_url ? (
                  <a href={recipe.source_url as string} target="_blank" rel="noopener" className="text-xs mt-4"
                    style={{ color: "var(--accent)", display: "block" }}>
                    View original
                  </a>
                ) : null}
              </div>
            </div>
          );
        })}
      </div>

      {initialRecipes.length === 0 && (
        <div className="empty-state">
          <div className="empty-state-title">No recipes yet</div>
          <div className="empty-state-desc">Click &quot;Scrape New Recipes&quot; to fetch recipes from food blogs.</div>
        </div>
      )}
    </div>
  );
}
