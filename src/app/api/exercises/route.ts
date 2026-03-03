import { NextRequest, NextResponse } from "next/server";
import { auth } from "@/lib/auth";
import { getExercises } from "@/lib/db";

export async function GET(req: NextRequest) {
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const params = req.nextUrl.searchParams;
  const exercises = await getExercises({
    requiresKneeBend: params.get("knee") === "true" ? undefined : false,
    category: params.get("category") || undefined,
    equipment: params.get("equipment") || undefined,
    muscle: params.get("muscle") || undefined,
    search: params.get("q") || undefined,
  });

  return NextResponse.json(exercises);
}
