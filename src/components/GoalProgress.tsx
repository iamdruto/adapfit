"use client";

interface GoalProgressProps {
  goal: Record<string, unknown> | null;
  progressPct: number;
  daysRemaining: number;
  onTrack: boolean;
  delta: number;
}

export default function GoalProgress({ goal, progressPct, daysRemaining, onTrack, delta }: GoalProgressProps) {
  if (!goal) {
    return (
      <div className="goal-card">
        <div className="goal-title" style={{ color: "var(--text-dim)" }}>No active goal</div>
        <p className="text-sm text-dim">Set a goal in your Profile to track progress.</p>
      </div>
    );
  }

  const barClass = delta >= -10 ? "" : delta >= -30 ? "behind" : "way-behind";

  return (
    <div className="goal-card">
      <div className="goal-title">{goal.title as string}</div>
      <div className="goal-meta">
        {goal.target_value ? `Target: ${String(goal.target_value)} ${String(goal.target_unit || "")}` : null}
        {goal.deadline ? ` · Due ${new Date(goal.deadline as string).toLocaleDateString()}` : null}
      </div>
      <div className="goal-bar-track">
        <div
          className={`goal-bar-fill ${barClass}`}
          style={{ width: `${Math.min(100, progressPct)}%` }}
        />
      </div>
      <div className="goal-stats">
        <span>{progressPct}% complete</span>
        <span>
          {daysRemaining > 0
            ? `${daysRemaining} days left`
            : daysRemaining === 0
            ? "Due today"
            : "Overdue"}
        </span>
      </div>
    </div>
  );
}
