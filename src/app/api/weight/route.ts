import { NextResponse } from "next/server";
import { auth } from "@/lib/auth";
import { logWeight, getWeightHistory } from "@/lib/db";

export async function GET() {
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  const history = await getWeightHistory(session.user.id, 90);
  return NextResponse.json(history);
}

export async function POST(request: Request) {
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  const { weight_kg, date } = await request.json();
  await logWeight(session.user.id, weight_kg, date);
  return NextResponse.json({ ok: true });
}
