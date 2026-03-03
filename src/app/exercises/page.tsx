import { auth } from "@/lib/auth";
import { redirect } from "next/navigation";
import { getExercises } from "@/lib/db";
import ExercisesClient from "./ExercisesClient";

export default async function ExercisesPage() {
  const session = await auth();
  if (!session?.user?.id) redirect("/login");

  const exercises = await getExercises({ requiresKneeBend: false });

  return (
    <div>
      <div className="page-header">
        <div className="page-title">Exercise Library</div>
        <div className="page-subtitle">{exercises.length} exercises</div>
      </div>
      <ExercisesClient initialExercises={exercises as Array<Record<string, unknown>>} />
    </div>
  );
}
