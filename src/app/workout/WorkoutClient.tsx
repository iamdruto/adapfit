"use client";

import { useState } from "react";

interface Props {
  initialPlan: Array<Record<string, unknown>> | null;
  planId: number | null;
  intensity: string | null;
}

export default function WorkoutClient({ initialPlan, planId, intensity }: Props) {
  const [plan, setPlan] = useState(initialPlan);
  const [generating, setGenerating] = useState(false);
  const [activeDay, setActiveDay] = useState(0);
  const [error, setError] = useState<string | null>(null);

  async function generate() {
    setGenerating(true);
    setError(null);
    try {
      const res = await fetch("/api/workout/generate", { method: "POST" });
      const data = await res.json();
      if (data.error) {
        setError(data.error);
      } else {
        setPlan(data.plan);
        setActiveDay(0);
      }
    } catch (e) {
      setError("Failed to generate workout plan");
    } finally {
      setGenerating(false);
    }
  }

  if (!plan) {
    return (
      <div className="empty-state">
        <div className="empty-state-title">No workout plan yet</div>
        <div className="empty-state-desc">Generate a personalized weekly plan based on your profile and goals.</div>
        <button className="btn btn-primary" onClick={generate} disabled={generating}>
          {generating ? (
            <><span className="spinner" style={{ width: 14, height: 14 }} /> Generating...</>
          ) : "Generate Workout Plan"}
        </button>
        {error && <div className="text-sm mt-8" style={{ color: "var(--red)" }}>{error}</div>}
      </div>
    );
  }

  const day = plan[activeDay];

  return (
    <div>
      <div className="flex justify-between items-center mb-16">
        {intensity && <span className={`badge ${intensity === "intense" ? "badge-red" : intensity === "light" ? "badge-green" : "badge-yellow"}`}>{intensity}</span>}
        <button className="btn btn-sm btn-secondary" onClick={generate} disabled={generating}>
          {generating ? "Regenerating..." : "Regenerate"}
        </button>
      </div>

      <div className="day-tabs">
        {plan.map((d, i) => (
          <button
            key={i}
            className={`day-tab ${i === activeDay ? "active" : ""}`}
            onClick={() => setActiveDay(i)}
          >
            {(d.day as string)?.slice(0, 3)}
          </button>
        ))}
      </div>

      {day && (
        <div className="card">
          <div className="flex justify-between items-center mb-8">
            <div className="card-title">{day.day as string}</div>
            <span className="badge badge-accent">{day.focus as string}</span>
          </div>

          {day.warmup ? (
            <div className="text-sm text-dim mb-8" style={{ fontStyle: "italic" }}>
              Warmup: {day.warmup as string}
            </div>
          ) : null}

          {(day.exercises as Array<Record<string, unknown>>)?.map((ex, i) => (
            <div key={i} className="flex items-center gap-8" style={{ padding: "8px 0", borderBottom: "1px solid var(--border2)" }}>
              <div style={{ flex: 1 }}>
                <div className="text-sm" style={{ fontWeight: 600 }}>{ex.name as string}</div>
                {ex.modification ? (
                  <div className="text-xs" style={{ color: "var(--yellow)", marginTop: 2 }}>
                    {ex.modification as string}
                  </div>
                ) : null}
              </div>
              <div className="text-xs text-dim" style={{ whiteSpace: "nowrap" }}>
                {String(ex.sets)}×{String(ex.reps)} · {String(ex.rest_sec)}s
              </div>
            </div>
          ))}

          {day.cooldown ? (
            <div className="text-sm text-dim mt-8" style={{ fontStyle: "italic" }}>
              Cooldown: {day.cooldown as string}
            </div>
          ) : null}
        </div>
      )}

      <div className="mt-16">
        <a href="/exercises" className="btn btn-sm btn-secondary">Browse Exercise Library</a>
      </div>
    </div>
  );
}
