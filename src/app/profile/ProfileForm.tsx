"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

const EQUIPMENT_OPTIONS = [
  "dumbbell", "barbell", "bands", "kettlebells", "exercise ball",
  "medicine ball", "foam roll", "cable", "machine", "e-z curl bar",
];

interface Props {
  profile: Record<string, unknown> | null;
  goals: Record<string, unknown>[];
}

export default function ProfileForm({ profile, goals }: Props) {
  const router = useRouter();
  const [saving, setSaving] = useState(false);

  const [form, setForm] = useState({
    name: (profile?.name as string) || "",
    weight_kg: (profile?.weight_kg as number) || 75,
    height_cm: (profile?.height_cm as number) || 175,
    age: (profile?.age as number) || 25,
    sex: (profile?.sex as string) || "M",
    fitness_level: (profile?.fitness_level as string) || "beginner",
    disability_desc: (profile?.disability_desc as string) || "",
    knee_bending: (profile?.knee_bending as boolean) || false,
    work_situation: (profile?.work_situation as string) || "sedentary",
    calorie_target: (profile?.calorie_target as number) || 1800,
    meal_mode: profile?.meal_mode !== false,
    equipment: (profile?.equipment as string) || "body only",
  });

  const goal1 = goals.find((g) => g.display_order === 1) || {};
  const goal2 = goals.find((g) => g.display_order === 2) || {};

  const [g1, setG1] = useState({
    title: (goal1.title as string) || "",
    goal_type: (goal1.goal_type as string) || "weight_loss",
    target_value: (goal1.target_value as number) || 0,
    target_unit: (goal1.target_unit as string) || "kg",
    deadline: (goal1.deadline as string)?.split("T")[0] || "",
  });

  const [g2, setG2] = useState({
    title: (goal2.title as string) || "",
    goal_type: (goal2.goal_type as string) || "muscle_gain",
    target_value: (goal2.target_value as number) || 0,
    target_unit: (goal2.target_unit as string) || "kg",
    deadline: (goal2.deadline as string)?.split("T")[0] || "",
  });

  const selectedEquip = new Set(form.equipment.split(",").map((s) => s.trim()));

  function toggleEquip(e: string) {
    const next = new Set(selectedEquip);
    if (next.has(e)) next.delete(e);
    else next.add(e);
    if (next.size === 0) next.add("body only");
    setForm({ ...form, equipment: Array.from(next).join(", ") });
  }

  async function handleSave() {
    setSaving(true);
    try {
      await fetch("/api/profile", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });

      const goalsPayload = [];
      if (g1.title && g1.deadline) {
        goalsPayload.push({
          ...g1,
          start_value: form.weight_kg,
          display_order: 1,
        });
      }
      if (g2.title && g2.deadline) {
        goalsPayload.push({
          ...g2,
          start_value: form.weight_kg,
          display_order: 2,
        });
      }

      if (goalsPayload.length > 0) {
        await fetch("/api/goals", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ goals: goalsPayload }),
        });
      }

      router.push("/");
      router.refresh();
    } finally {
      setSaving(false);
    }
  }

  return (
    <div style={{ maxWidth: 600 }}>
      {/* Profile Section */}
      <div className="card mb-16">
        <div className="card-title">Physical Profile</div>

        <div className="form-row mb-8">
          <div className="form-group">
            <label>Weight (kg)</label>
            <input type="number" step="0.1" value={form.weight_kg}
              onChange={(e) => setForm({ ...form, weight_kg: parseFloat(e.target.value) })} />
          </div>
          <div className="form-group">
            <label>Height (cm)</label>
            <input type="number" value={form.height_cm}
              onChange={(e) => setForm({ ...form, height_cm: parseFloat(e.target.value) })} />
          </div>
        </div>

        <div className="form-row-3 mb-8">
          <div className="form-group">
            <label>Age</label>
            <input type="number" value={form.age}
              onChange={(e) => setForm({ ...form, age: parseInt(e.target.value) })} />
          </div>
          <div className="form-group">
            <label>Sex</label>
            <select value={form.sex} onChange={(e) => setForm({ ...form, sex: e.target.value })}>
              <option value="M">Male</option>
              <option value="F">Female</option>
            </select>
          </div>
          <div className="form-group">
            <label>Fitness Level</label>
            <select value={form.fitness_level} onChange={(e) => setForm({ ...form, fitness_level: e.target.value })}>
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>
          </div>
        </div>

        <div className="form-group">
          <label>Disability / Limitations</label>
          <textarea rows={2} value={form.disability_desc}
            onChange={(e) => setForm({ ...form, disability_desc: e.target.value })}
            placeholder="e.g. Cannot bend knee" />
        </div>

        <div className="form-group">
          <label>Can bend knee?</label>
          <div className="toggle">
            <input type="checkbox" checked={form.knee_bending}
              onChange={(e) => setForm({ ...form, knee_bending: e.target.checked })} />
            <span className="toggle-slider" onClick={() => setForm({ ...form, knee_bending: !form.knee_bending })} />
          </div>
        </div>

        <div className="form-group">
          <label>Work Situation</label>
          <select value={form.work_situation} onChange={(e) => setForm({ ...form, work_situation: e.target.value })}>
            <option value="sedentary">Sedentary (desk job)</option>
            <option value="mixed">Mixed (some movement)</option>
            <option value="active">Active (on feet all day)</option>
          </select>
        </div>

        <div className="form-group">
          <label>Equipment Available</label>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {EQUIPMENT_OPTIONS.map((eq) => (
              <button
                key={eq}
                type="button"
                className={`btn btn-sm ${selectedEquip.has(eq) ? "btn-primary" : "btn-secondary"}`}
                onClick={() => toggleEquip(eq)}
              >
                {eq}
              </button>
            ))}
          </div>
        </div>

        <div className="form-row">
          <div className="form-group">
            <label>Daily Calorie Target</label>
            <input type="number" value={form.calorie_target}
              onChange={(e) => setForm({ ...form, calorie_target: parseInt(e.target.value) })} />
          </div>
          <div className="form-group">
            <label>Meal Planning</label>
            <div className="toggle" style={{ marginTop: 8 }}>
              <input type="checkbox" checked={form.meal_mode}
                onChange={(e) => setForm({ ...form, meal_mode: e.target.checked })} />
              <span className="toggle-slider" onClick={() => setForm({ ...form, meal_mode: !form.meal_mode })} />
            </div>
          </div>
        </div>
      </div>

      {/* Goals Section */}
      <div className="card mb-16">
        <div className="card-title">Goals</div>
        <p className="text-sm text-dim mb-16">
          Set up to 2 sequential goals. When Goal 1 is achieved or its deadline passes, Goal 2 becomes active.
        </p>

        <div style={{ marginBottom: 16 }}>
          <div className="text-sm" style={{ fontWeight: 600, marginBottom: 8, color: "var(--accent)" }}>
            Goal 1 (Active First)
          </div>
          <div className="form-group">
            <label>Title</label>
            <input type="text" placeholder="e.g. Lose 5kg" value={g1.title}
              onChange={(e) => setG1({ ...g1, title: e.target.value })} />
          </div>
          <div className="form-row-4">
            <div className="form-group">
              <label>Type</label>
              <select value={g1.goal_type} onChange={(e) => setG1({ ...g1, goal_type: e.target.value })}>
                <option value="weight_loss">Weight Loss</option>
                <option value="muscle_gain">Muscle Gain</option>
                <option value="custom">Custom</option>
              </select>
            </div>
            <div className="form-group">
              <label>Target</label>
              <input type="number" step="0.1" value={g1.target_value || ""}
                onChange={(e) => setG1({ ...g1, target_value: parseFloat(e.target.value) })} />
            </div>
            <div className="form-group">
              <label>Unit</label>
              <select value={g1.target_unit} onChange={(e) => setG1({ ...g1, target_unit: e.target.value })}>
                <option value="kg">kg</option>
                <option value="%">%</option>
                <option value="reps">reps</option>
              </select>
            </div>
            <div className="form-group">
              <label>Deadline</label>
              <input type="date" value={g1.deadline}
                onChange={(e) => setG1({ ...g1, deadline: e.target.value })} />
            </div>
          </div>
        </div>

        <div>
          <div className="text-sm" style={{ fontWeight: 600, marginBottom: 8, color: "var(--text-dim)" }}>
            Goal 2 (After Goal 1)
          </div>
          <div className="form-group">
            <label>Title</label>
            <input type="text" placeholder="e.g. Build muscle" value={g2.title}
              onChange={(e) => setG2({ ...g2, title: e.target.value })} />
          </div>
          <div className="form-row-4">
            <div className="form-group">
              <label>Type</label>
              <select value={g2.goal_type} onChange={(e) => setG2({ ...g2, goal_type: e.target.value })}>
                <option value="weight_loss">Weight Loss</option>
                <option value="muscle_gain">Muscle Gain</option>
                <option value="custom">Custom</option>
              </select>
            </div>
            <div className="form-group">
              <label>Target</label>
              <input type="number" step="0.1" value={g2.target_value || ""}
                onChange={(e) => setG2({ ...g2, target_value: parseFloat(e.target.value) })} />
            </div>
            <div className="form-group">
              <label>Unit</label>
              <select value={g2.target_unit} onChange={(e) => setG2({ ...g2, target_unit: e.target.value })}>
                <option value="kg">kg</option>
                <option value="%">%</option>
                <option value="reps">reps</option>
              </select>
            </div>
            <div className="form-group">
              <label>Deadline</label>
              <input type="date" value={g2.deadline}
                onChange={(e) => setG2({ ...g2, deadline: e.target.value })} />
            </div>
          </div>
        </div>
      </div>

      <button className="btn btn-primary" onClick={handleSave} disabled={saving}
        style={{ width: "100%", padding: "12px 24px", fontSize: 14 }}>
        {saving ? "Saving..." : "Save Profile & Goals"}
      </button>
    </div>
  );
}
