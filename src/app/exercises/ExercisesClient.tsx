"use client";

import { useState } from "react";

interface Props {
  initialExercises: Array<Record<string, unknown>>;
}

export default function ExercisesClient({ initialExercises }: Props) {
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const categories = [...new Set(initialExercises.map((e) => e.category as string).filter(Boolean))].sort();

  const filtered = initialExercises.filter((ex) => {
    if (search && !(ex.name as string).toLowerCase().includes(search.toLowerCase())) return false;
    if (categoryFilter && ex.category !== categoryFilter) return false;
    return true;
  });

  return (
    <div>
      <div className="filter-bar">
        <select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)}>
          <option value="">All Categories</option>
          {categories.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
        <input
          type="text"
          placeholder="Search exercises..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{ flex: 1, minWidth: 200 }}
        />
      </div>

      <div className="card-grid">
        {filtered.slice(0, 50).map((ex) => {
          const images = ex.images as string[] || [];
          const muscles = ex.primary_muscles as string[] || [];
          const instructions = ex.instructions as string[] || [];
          const isExpanded = expandedId === (ex.id as string);

          return (
            <div key={ex.id as string} className="exercise-card" onClick={() => setExpandedId(isExpanded ? null : ex.id as string)}>
              {images.length > 0 && (
                <div className="exercise-images">
                  {images.slice(0, 2).map((img, i) => (
                    <img key={i} src={`https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/exercises/${img}`}
                      alt="" loading="lazy" />
                  ))}
                </div>
              )}
              <div className="exercise-body">
                <div className="exercise-name">{ex.name as string}</div>
                <div className="exercise-meta">
                  {muscles.map((m) => (
                    <span key={m} className="badge badge-accent">{m}</span>
                  ))}
                  {ex.equipment ? <span className="badge">{ex.equipment as string}</span> : null}
                  {ex.level ? <span className="badge">{ex.level as string}</span> : null}
                </div>
                {isExpanded && instructions.length > 0 && (
                  <div style={{ marginTop: 8, paddingTop: 8, borderTop: "1px solid var(--border)", fontSize: 12, color: "var(--text-dim)" }}>
                    <ol style={{ paddingLeft: 16 }}>
                      {instructions.map((inst, i) => (
                        <li key={i} style={{ marginBottom: 4 }}>{inst}</li>
                      ))}
                    </ol>
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {filtered.length > 50 && (
        <div className="text-sm text-dim mt-16" style={{ textAlign: "center" }}>
          Showing 50 of {filtered.length} exercises. Use search to narrow down.
        </div>
      )}
    </div>
  );
}
