import { readFileSync } from "fs";
import { join } from "path";
import { insertExercise } from "./db";

const KNEE_BEND_EXERCISES = new Set([
  "squat", "lunge", "leg_press", "leg_extension", "leg_curl",
  "step_up", "box_jump", "jump_squat", "pistol_squat",
  "bulgarian_split_squat", "goblet_squat", "front_squat",
  "hack_squat", "sissy_squat", "wall_sit",
]);

function requiresKneeBend(id: string, name: string): boolean {
  const lower = (id + " " + name).toLowerCase();
  for (const term of KNEE_BEND_EXERCISES) {
    if (lower.includes(term.replace(/_/g, " ")) || lower.includes(term.replace(/_/g, "-"))) {
      return true;
    }
  }
  return false;
}

export async function seedExercises() {
  const dataPath = join(process.cwd(), "data", "exercises.json");
  const raw = readFileSync(dataPath, "utf-8");
  const exercises = JSON.parse(raw) as Array<Record<string, unknown>>;

  let count = 0;
  for (const ex of exercises) {
    await insertExercise({
      ...ex,
      requires_knee_bend: requiresKneeBend(ex.id as string, ex.name as string),
    });
    count++;
  }
  return count;
}
