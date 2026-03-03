import { NextResponse } from "next/server";
import { auth } from "@/lib/auth";
import { getProfile, upsertProfile } from "@/lib/db";

export async function GET() {
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  const profile = await getProfile(session.user.id);
  return NextResponse.json(profile);
}

export async function POST(request: Request) {
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  const data = await request.json();
  await upsertProfile(session.user.id, data);
  return NextResponse.json({ ok: true });
}
