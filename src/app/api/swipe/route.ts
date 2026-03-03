import { NextResponse } from "next/server";
import { auth } from "@/lib/auth";
import { getSwipedIngredients, savePreference } from "@/lib/db";
import { readFileSync } from "fs";
import { join } from "path";

let _ingredients: Array<{ name: string; category: string }> | null = null;

function loadIngredients() {
  if (!_ingredients) {
    const data = readFileSync(join(process.cwd(), "data", "common_ingredients.json"), "utf-8");
    _ingredients = JSON.parse(data);
  }
  return _ingredients!;
}

export async function GET() {
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const all = loadIngredients();
  const swiped = await getSwipedIngredients(session.user.id);
  const unswiped = all.filter((i) => !swiped.has(i.name));

  return NextResponse.json({
    ingredients: unswiped,
    total: all.length,
    swiped: swiped.size,
  });
}

export async function POST(request: Request) {
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const { ingredient, category, preference } = await request.json();
  await savePreference(session.user.id, ingredient, category || "", preference);
  return NextResponse.json({ ok: true });
}
