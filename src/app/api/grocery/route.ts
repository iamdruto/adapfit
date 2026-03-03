import { NextResponse } from "next/server";
import { auth } from "@/lib/auth";
import { toggleGroceryItem } from "@/lib/db";

export async function POST(request: Request) {
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const url = new URL(request.url);
  const action = url.searchParams.get("action");
  const id = parseInt(url.searchParams.get("id") || "0");

  if (action === "toggle" && id) {
    const item = await toggleGroceryItem(session.user.id, id);
    return NextResponse.json({ ok: true, item });
  }

  return NextResponse.json({ error: "Unknown action" }, { status: 400 });
}
