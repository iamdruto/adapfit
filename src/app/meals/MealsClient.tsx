"use client";

import { useState } from "react";

interface Props {
  initialPlan: Array<Record<string, unknown>> | null;
  groceryItems: Array<Record<string, unknown>>;
}

export default function MealsClient({ initialPlan, groceryItems: initialGrocery }: Props) {
  const [plan, setPlan] = useState(initialPlan);
  const [generating, setGenerating] = useState(false);
  const [activeDay, setActiveDay] = useState(0);
  const [activeTab, setActiveTab] = useState<"meals" | "grocery">("meals");
  const [grocery, setGrocery] = useState(initialGrocery);
  const [error, setError] = useState<string | null>(null);

  async function generate() {
    setGenerating(true);
    setError(null);
    try {
      const res = await fetch("/api/meals/generate", { method: "POST" });
      const data = await res.json();
      if (data.error) {
        setError(data.error);
      } else {
        setPlan(data.plan);
        setActiveDay(0);
      }
    } catch {
      setError("Failed to generate meal plan");
    } finally {
      setGenerating(false);
    }
  }

  async function toggleItem(id: number) {
    const res = await fetch(`/api/grocery?action=toggle&id=${id}`, { method: "POST" });
    if (res.ok) {
      setGrocery((prev) =>
        prev.map((item) =>
          (item.id as number) === id ? { ...item, checked: !item.checked } : item
        )
      );
    }
  }

  // Group grocery by section
  const sections: Record<string, Array<Record<string, unknown>>> = {};
  for (const item of grocery) {
    const sec = (item.store_section as string) || "Other";
    if (!sections[sec]) sections[sec] = [];
    sections[sec].push(item);
  }

  return (
    <div>
      <div className="seg-control mb-16">
        <button className={`seg-item ${activeTab === "meals" ? "active" : ""}`} onClick={() => setActiveTab("meals")}>
          Meal Plan
        </button>
        <button className={`seg-item ${activeTab === "grocery" ? "active" : ""}`} onClick={() => setActiveTab("grocery")}>
          Grocery List
        </button>
      </div>

      {activeTab === "meals" && (
        <>
          {!plan ? (
            <div className="empty-state">
              <div className="empty-state-title">No meal plan yet</div>
              <div className="empty-state-desc">Swipe some ingredients first, then generate a plan.</div>
              <div className="flex gap-8" style={{ justifyContent: "center" }}>
                <a href="/swiper" className="btn btn-secondary">Swipe Ingredients</a>
                <button className="btn btn-primary" onClick={generate} disabled={generating}>
                  {generating ? "Generating..." : "Generate Plan"}
                </button>
              </div>
              {error && <div className="text-sm mt-8" style={{ color: "var(--red)" }}>{error}</div>}
            </div>
          ) : (
            <>
              <div className="flex justify-between items-center mb-16">
                <a href="/recipes" className="btn btn-sm btn-secondary">Recipe Library</a>
                <button className="btn btn-sm btn-secondary" onClick={generate} disabled={generating}>
                  {generating ? "Regenerating..." : "Regenerate"}
                </button>
              </div>

              <div className="day-tabs">
                {plan.map((d, i) => (
                  <button key={i} className={`day-tab ${i === activeDay ? "active" : ""}`}
                    onClick={() => setActiveDay(i)}>
                    {(d.day as string)?.slice(0, 3)}
                  </button>
                ))}
              </div>

              {plan[activeDay] && (
                <div className="card">
                  <div className="card-title">{plan[activeDay].day as string}</div>
                  {(plan[activeDay].meals as Array<Record<string, unknown>>)?.map((meal, i) => (
                    <div key={i} className="flex items-center gap-8" style={{ padding: "8px 0", borderBottom: "1px solid var(--border2)" }}>
                      <span className="badge badge-accent">{meal.meal_type as string}</span>
                      <span className="text-sm" style={{ fontWeight: 500 }}>{meal.title as string}</span>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </>
      )}

      {activeTab === "grocery" && (
        <>
          {grocery.length === 0 ? (
            <div className="empty-state">
              <div className="empty-state-title">No grocery list</div>
              <div className="empty-state-desc">Generate a meal plan first, then the grocery list will be created.</div>
            </div>
          ) : (
            <div>
              {Object.entries(sections).map(([section, items]) => (
                <div key={section} className="card mb-8">
                  <div className="card-title">{section}</div>
                  {items.map((item) => (
                    <label key={item.id as number}
                      className={`check-item ${item.checked ? "checked" : ""}`}
                      style={{ cursor: "pointer" }}>
                      <input type="checkbox" checked={item.checked as boolean}
                        onChange={() => toggleItem(item.id as number)} />
                      {item.ingredient as string}
                    </label>
                  ))}
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
