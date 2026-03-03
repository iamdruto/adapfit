import { getActiveGoal, getWeightHistory } from "./db";

export type MascotState = "idle" | "wave" | "glam" | "cozy" | "panic" | "sip" | "sad" | "sleep";

export interface GoalProgress {
  goal: Record<string, unknown> | null;
  progressPct: number;
  daysRemaining: number;
  daysElapsed: number;
  timePct: number;
  onTrack: boolean;
  delta: number;
  mascotState: MascotState;
  mascotSpeech: string;
}

const MASCOT_SPEECH: Record<MascotState, string> = {
  glam: "You're crushing it!",
  wave: "Keep it up!",
  cozy: "You've got this.",
  sip: "Taking a breather?",
  idle: "Let's get back on track!",
  panic: "We need to catch up!",
  sad: "Don't give up...",
  sleep: "Rest day. Recharge!",
};

export async function calculateProgress(userId: string): Promise<GoalProgress> {
  const goal = await getActiveGoal(userId);

  if (!goal) {
    return {
      goal: null,
      progressPct: 0,
      daysRemaining: 0,
      daysElapsed: 0,
      timePct: 0,
      onTrack: true,
      delta: 0,
      mascotState: "idle",
      mascotSpeech: MASCOT_SPEECH.idle,
    };
  }

  const created = new Date(goal.created_at as string);
  const deadline = new Date(goal.deadline as string);
  const today = new Date();
  const totalDays = Math.max(1, Math.floor((deadline.getTime() - created.getTime()) / 86400000));
  const elapsedDays = Math.floor((today.getTime() - created.getTime()) / 86400000);
  const daysRemaining = Math.floor((deadline.getTime() - today.getTime()) / 86400000);
  const timePct = Math.min(100, (elapsedDays / totalDays) * 100);

  let progressPct = 0;

  if (goal.goal_type === "weight_loss") {
    const weightHistory = await getWeightHistory(userId, 1);
    if (weightHistory.length > 0 && goal.start_value && goal.target_value) {
      const current = weightHistory[0].weight_kg as number;
      const start = goal.start_value as number;
      const target = goal.target_value as number;
      const totalChange = start - target;
      const actualChange = start - current;
      progressPct = totalChange > 0 ? Math.min(100, Math.max(0, (actualChange / totalChange) * 100)) : 0;
    }
  } else if (goal.goal_type === "muscle_gain") {
    // Use time-based progress as proxy (user logs workouts)
    progressPct = Math.min(100, timePct * 1.0);
  }

  const delta = progressPct - timePct;
  let mascotState: MascotState;

  if ((goal.status as string) === "achieved") {
    mascotState = "wave";
  } else if (daysRemaining <= 0) {
    mascotState = "sad";
  } else if (today.getDay() === 0) {
    // Sunday = rest day
    mascotState = "sleep";
  } else if (delta >= 10) {
    mascotState = "glam";
  } else if (delta >= 0) {
    mascotState = "wave";
  } else if (delta >= -10) {
    mascotState = "cozy";
  } else if (delta >= -20) {
    mascotState = "sip";
  } else if (delta >= -30) {
    mascotState = "idle";
  } else if (delta >= -50) {
    mascotState = "panic";
  } else {
    mascotState = "sad";
  }

  return {
    goal,
    progressPct: Math.round(progressPct * 10) / 10,
    daysRemaining,
    daysElapsed: elapsedDays,
    timePct: Math.round(timePct * 10) / 10,
    onTrack: delta >= -10,
    delta: Math.round(delta * 10) / 10,
    mascotState,
    mascotSpeech: MASCOT_SPEECH[mascotState],
  };
}
