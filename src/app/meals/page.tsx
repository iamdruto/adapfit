import { auth } from "@/lib/auth";
import { redirect } from "next/navigation";
import { getProfile, getActiveMealPlan, getGroceryList } from "@/lib/db";
import MealsClient from "./MealsClient";

function currentWeekStart() {
  const today = new Date();
  const monday = new Date(today);
  monday.setDate(today.getDate() - today.getDay() + (today.getDay() === 0 ? -6 : 1));
  return monday.toISOString().split("T")[0];
}

export default async function MealsPage() {
  const session = await auth();
  if (!session?.user?.id) redirect("/login");

  const profile = await getProfile(session.user.id);
  if (!profile) redirect("/profile");

  const week = currentWeekStart();
  const plan = await getActiveMealPlan(session.user.id, week);
  const groceryItems = await getGroceryList(session.user.id, week);

  return (
    <div>
      <div className="page-header">
        <div className="page-title">Meals</div>
        <div className="page-subtitle">Weekly meal plan & grocery list</div>
      </div>
      <MealsClient
        initialPlan={plan?.plan_json as Array<Record<string, unknown>> | null}
        groceryItems={groceryItems as Array<Record<string, unknown>>}
      />
    </div>
  );
}
