import { auth } from "@/lib/auth";
import { redirect } from "next/navigation";
import { getProfile, getActiveWorkoutPlan } from "@/lib/db";
import WorkoutClient from "./WorkoutClient";

function currentWeekStart() {
  const today = new Date();
  const monday = new Date(today);
  monday.setDate(today.getDate() - today.getDay() + (today.getDay() === 0 ? -6 : 1));
  return monday.toISOString().split("T")[0];
}

export default async function WorkoutPage() {
  const session = await auth();
  if (!session?.user?.id) redirect("/login");

  const profile = await getProfile(session.user.id);
  if (!profile) redirect("/profile");

  const week = currentWeekStart();
  const plan = await getActiveWorkoutPlan(session.user.id, week);

  return (
    <div>
      <div className="page-header">
        <div className="flex justify-between items-center">
          <div>
            <div className="page-title">Workout</div>
            <div className="page-subtitle">Week of {week}</div>
          </div>
        </div>
      </div>
      <WorkoutClient
        initialPlan={plan?.plan_json as Array<Record<string, unknown>> | null}
        planId={plan?.id as number | null}
        intensity={plan?.intensity as string | null}
      />
    </div>
  );
}
