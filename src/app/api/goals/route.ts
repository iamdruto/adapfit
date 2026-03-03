import { NextResponse } from "next/server";
import { auth } from "@/lib/auth";
import { getGoals, upsertGoals } from "@/lib/db";

export async function GET() {
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  const goals = await getGoals(session.user.id);
  return NextResponse.json(goals);
}

export async function POST(request: Request) {
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  const { goals } = await request.json();
  await upsertGoals(session.user.id, goals);
  return NextResponse.json({ ok: true });
}
