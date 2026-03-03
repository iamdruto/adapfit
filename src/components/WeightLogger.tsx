"use client";

import { useState } from "react";

interface WeightLoggerProps {
  currentWeight: number | null;
}

export default function WeightLogger({ currentWeight }: WeightLoggerProps) {
  const [weight, setWeight] = useState(currentWeight?.toString() || "");
  const [saved, setSaved] = useState(false);

  async function handleSave() {
    if (!weight) return;
    const today = new Date().toISOString().split("T")[0];
    const res = await fetch("/api/weight", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ weight_kg: parseFloat(weight), date: today }),
    });
    if (res.ok) {
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    }
  }

  return (
    <div className="card">
      <div className="card-title">Log Weight</div>
      <div className="flex gap-8 items-center">
        <input
          type="number"
          step="0.1"
          placeholder="e.g. 75.5"
          value={weight}
          onChange={(e) => setWeight(e.target.value)}
          style={{
            flex: 1,
            padding: "8px 12px",
            background: "var(--bg-window)",
            border: "1px solid var(--border)",
            borderRadius: "8px",
            color: "var(--text)",
            fontSize: "13px",
            outline: "none",
          }}
        />
        <span className="text-sm text-dim">kg</span>
        <button className="btn btn-sm btn-primary" onClick={handleSave}>
          {saved ? "Saved ✓" : "Log"}
        </button>
      </div>
    </div>
  );
}
