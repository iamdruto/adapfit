import { auth } from "@/lib/auth";
import { redirect } from "next/navigation";
import { getProfile, getActiveWorkoutPlan, getActiveMealPlan, getWeightHistory, autoTransitionGoals, getPreferenceStats } from "@/lib/db";
import { calculateProgress } from "@/lib/goals";
import Mascot from "@/components/Mascot";
import GoalProgress from "@/components/GoalProgress";
import WeightLogger from "@/components/WeightLogger";

function currentWeekStart() {
  const today = new Date();
  const monday = new Date(today);
  monday.setDate(today.getDate() - today.getDay() + (today.getDay() === 0 ? -6 : 1));
  return monday.toISOString().split("T")[0];
}

export default async function TrackerPage() {
  const session = await auth();
  if (!session?.user?.id) redirect("/login");

  const userId = session.user.id;
  const profile = await getProfile(userId);
  if (!profile) redirect("/profile");

  await autoTransitionGoals(userId);
  const progress = await calculateProgress(userId);
  const week = currentWeekStart();
  const workoutPlan = await getActiveWorkoutPlan(userId, week);
  const mealPlan = profile.meal_mode ? await getActiveMealPlan(userId, week) : null;
  const weightHistory = await getWeightHistory(userId, 7);
  const prefStats = await getPreferenceStats(userId);

  const todayName = new Date().toLocaleDateString("en-US", { weekday: "long" });
  const todayWorkout = workoutPlan?.plan_json
    ? (workoutPlan.plan_json as Array<Record<string, unknown>>).find(
        (d) => d.day === todayName
      )
    : null;
  const todayMeals = mealPlan?.plan_json
    ? (mealPlan.plan_json as Array<Record<string, unknown>>).find(
        (d) => d.day === todayName
      )
    : null;

  return (
    <div className="tracker-stack">
      <Mascot state={progress.mascotState} speech={progress.mascotSpeech} />

      <GoalProgress
        goal={progress.goal}
        progressPct={progress.progressPct}
        daysRemaining={progress.daysRemaining}
        onTrack={progress.onTrack}
        delta={progress.delta}
      />

      {/* Today's Workout */}
      <div className="card">
        <div className="flex justify-between items-center mb-8">
          <div className="card-title">Today&apos;s Workout</div>
          {!workoutPlan && (
            <a href="/workout" className="btn btn-sm btn-primary">Generate</a>
          )}
        </div>
        {todayWorkout ? (
          <div>
            <div className="text-sm text-dim mb-8">{todayWorkout.focus as string}</div>
            {(todayWorkout.exercises as Array<Record<string, unknown>>)?.map((ex, i) => (
              <div key={i} className="flex items-center gap-8" style={{ padding: "6px 0", borderBottom: "1px solid var(--border2)" }}>
                <span className="text-sm" style={{ fontWeight: 600 }}>{ex.name as string}</span>
                <span className="text-xs text-dim" style={{ marginLeft: "auto" }}>
                  {String(ex.sets)}×{String(ex.reps)} · {String(ex.rest_sec)}s rest
                </span>
              </div>
            ))}
          </div>
        ) : workoutPlan ? (
          <div className="text-sm text-dim">Rest day! 🎉</div>
        ) : (
          <div className="text-sm text-dim">No workout plan yet. Generate one from the Workout page.</div>
        )}
      </div>

      {/* Today's Meals */}
      {profile.meal_mode ? (
        <div className="card">
          <div className="flex justify-between items-center mb-8">
            <div className="card-title">Today&apos;s Meals</div>
            {!mealPlan && (
              <a href="/meals" className="btn btn-sm btn-primary">Plan</a>
            )}
          </div>
          {todayMeals ? (
            <div>
              {(todayMeals.meals as Array<Record<string, unknown>>)?.map((meal, i) => (
                <div key={i} className="flex items-center gap-8" style={{ padding: "6px 0", borderBottom: "1px solid var(--border2)" }}>
                  <span className="badge badge-accent">{meal.meal_type as string}</span>
                  <span className="text-sm">{meal.title as string}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-sm text-dim">No meal plan yet. Swipe some ingredients first!</div>
          )}
        </div>
      ) : null}

      {/* Quick Weight Log */}
      <WeightLogger
        currentWeight={weightHistory.length > 0 ? (weightHistory[0].weight_kg as number) : null}
      />

      {/* Quick Stats */}
      <div className="card">
        <div className="card-title">Quick Stats</div>
        <div className="flex gap-12" style={{ flexWrap: "wrap" }}>
          <div>
            <div className="text-xs text-dim">Weight</div>
            <div style={{ fontWeight: 600 }}>
              {weightHistory.length > 0 ? `${String(weightHistory[0].weight_kg)} kg` : "—"}
            </div>
          </div>
          <div>
            <div className="text-xs text-dim">Calories</div>
            <div style={{ fontWeight: 600 }}>{String(profile.calorie_target || "—")} kcal</div>
          </div>
          <div>
            <div className="text-xs text-dim">Foods Swiped</div>
            <div style={{ fontWeight: 600 }}>{prefStats.total} / 162</div>
          </div>
        </div>
      </div>
    </div>
  );
}
