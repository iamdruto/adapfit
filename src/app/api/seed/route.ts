import { NextResponse } from "next/server";
import { auth } from "@/lib/auth";
import { initDb } from "@/lib/db";
import { seedExercises } from "@/lib/seed";

export const maxDuration = 300;

export async function POST() {
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  await initDb();
  const count = await seedExercises();

  return NextResponse.json({ message: `Database initialized. Seeded ${count} exercises.` });
}
