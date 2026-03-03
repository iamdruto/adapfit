import { NextResponse } from "next/server";
import { auth } from "@/lib/auth";
import { getProfile, getExercises, getActiveGoal, createWorkoutPlan } from "@/lib/db";
import { generateWorkoutPlan } from "@/lib/gemini";

export const maxDuration = 120;

function currentWeekStart() {
  const today = new Date();
  const monday = new Date(today);
  monday.setDate(today.getDate() - today.getDay() + (today.getDay() === 0 ? -6 : 1));
  return monday.toISOString().split("T")[0];
}

export async function POST() {
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  try {
    const profile = await getProfile(session.user.id);
    if (!profile) return NextResponse.json({ error: "Profile not set up" }, { status: 400 });

    const profileEquip = new Set(
      ((profile.equipment as string) || "body only").split(",").map((s: string) => s.trim())
    );
    const allowedEquip = new Set([...profileEquip, "body only", "other"]);

    let allExercises = await getExercises({ requiresKneeBend: profile.knee_bending ? undefined : false });
    allExercises = allExercises.filter((ex) => allowedEquip.has((ex.equipment as string) || "body only"));

    const goal = await getActiveGoal(session.user.id);
    const { plan, intensity } = await generateWorkoutPlan(
      profile as Record<string, unknown>,
      allExercises,
      null,
      goal as Record<string, unknown> | null
    );

    const week = currentWeekStart();
    await createWorkoutPlan(session.user.id, week, plan, null, intensity);

    return NextResponse.json({ plan, intensity });
  } catch (e) {
    console.error("Workout generation failed:", e);
    return NextResponse.json({ error: String(e) }, { status: 500 });
  }
}
