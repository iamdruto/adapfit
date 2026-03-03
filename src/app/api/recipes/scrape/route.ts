import { NextResponse } from "next/server";
import { auth } from "@/lib/auth";
import { insertRecipe } from "@/lib/db";

export const maxDuration = 300;

const SOURCES = [
  { base: "https://www.skinnytaste.com", sitemap: "https://www.skinnytaste.com/sitemap_index.xml" },
  { base: "https://minimalistbaker.com", sitemap: "https://minimalistbaker.com/sitemap_index.xml" },
];

async function fetchSitemap(url: string): Promise<string[]> {
  try {
    const res = await fetch(url, { headers: { "User-Agent": "AdapFit/1.0 (recipe indexer)" } });
    const text = await res.text();
    return [...text.matchAll(/<loc>(https?:\/\/[^<]+)<\/loc>/g)].map((m) => m[1]);
  } catch {
    return [];
  }
}

function extractJsonLd(html: string): Record<string, unknown>[] {
  const results: Record<string, unknown>[] = [];
  const re = /<script[^>]*type="application\/ld\+json"[^>]*>(.*?)<\/script>/gs;
  let match;
  while ((match = re.exec(html)) !== null) {
    try {
      const parsed = JSON.parse(match[1]);
      if (Array.isArray(parsed)) results.push(...parsed);
      else results.push(parsed);
    } catch { /* skip */ }
  }
  return results;
}

function findRecipe(blocks: Record<string, unknown>[]): Record<string, unknown> | null {
  for (const block of blocks) {
    if (block["@type"] === "Recipe" || (Array.isArray(block["@type"]) && (block["@type"] as string[]).includes("Recipe"))) return block;
    if (block["@graph"]) {
      for (const item of block["@graph"] as Record<string, unknown>[]) {
        if (item["@type"] === "Recipe" || (Array.isArray(item["@type"]) && (item["@type"] as string[]).includes("Recipe"))) return item;
      }
    }
  }
  return null;
}

function parseDuration(iso: string): number | null {
  if (!iso) return null;
  const m = iso.match(/PT(?:(\d+)H)?(?:(\d+)M)?/);
  if (!m) return null;
  return (parseInt(m[1] || "0") * 60) + parseInt(m[2] || "0");
}

export async function POST() {
  const session = await auth();
  if (!session?.user?.id) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  let totalSaved = 0;

  for (const source of SOURCES) {
    try {
      const indexUrls = await fetchSitemap(source.sitemap);
      const postSitemaps = indexUrls.filter((u) => u.includes("post-sitemap"));
      const sitemaps = postSitemaps.length > 0 ? postSitemaps : [source.sitemap];

      let allUrls: string[] = [];
      for (const sm of sitemaps) {
        allUrls.push(...await fetchSitemap(sm));
      }

      const skip = ["/category/", "/tag/", "/page/", "/author/", "/sitemap", "/feed/"];
      allUrls = allUrls.filter((u) => !skip.some((s) => u.includes(s)));
      allUrls = allUrls.sort(() => Math.random() - 0.5).slice(0, 30);

      for (const url of allUrls) {
        try {
          const res = await fetch(url, { headers: { "User-Agent": "AdapFit/1.0" } });
          const html = await res.text();
          const jsonLd = extractJsonLd(html);
          const recipe = findRecipe(jsonLd);
          if (!recipe) continue;

          const ingredients = (recipe.recipeIngredient as string[] || []).map((s) =>
            typeof s === "string" ? s.replace(/<[^>]+>/g, "").trim() : String(s)
          );
          const instructions = (recipe.recipeInstructions as Array<string | Record<string, unknown>> || []).map((item) =>
            typeof item === "string" ? item.replace(/<[^>]+>/g, "").trim() : ((item as Record<string, string>).text || "").replace(/<[^>]+>/g, "").trim()
          ).filter(Boolean);

          if (!ingredients.length || !instructions.length) continue;

          const totalTime = parseDuration(recipe.totalTime as string) ||
            (parseDuration(recipe.prepTime as string) || 0) + (parseDuration(recipe.cookTime as string) || 0) || null;
          if (totalTime && totalTime > 45) continue;
          if (ingredients.length > 12) continue;

          let calories: number | null = null;
          const nutrition = recipe.nutrition as Record<string, unknown> | undefined;
          if (nutrition?.calories) {
            const cm = String(nutrition.calories).match(/(\d+)/);
            if (cm) calories = parseInt(cm[1]);
          }

          let imageUrl: string | null = null;
          const rawImage = recipe.image;
          if (typeof rawImage === "string") imageUrl = rawImage;
          else if (Array.isArray(rawImage) && rawImage[0]) {
            imageUrl = typeof rawImage[0] === "string" ? rawImage[0] : (rawImage[0] as Record<string, string>).url;
          } else if (rawImage && typeof rawImage === "object") {
            imageUrl = (rawImage as Record<string, string>).url;
          }

          await insertRecipe({
            title: ((recipe.name as string) || "").replace(/<[^>]+>/g, "").trim(),
            source: "scraped",
            source_url: url,
            image_url: imageUrl,
            ingredients,
            directions: instructions,
            prep_time_min: parseDuration(recipe.prepTime as string),
            cook_time_min: parseDuration(recipe.cookTime as string),
            total_time_min: totalTime,
            ingredient_count: ingredients.length,
            calories,
            servings: recipe.recipeYield ? parseInt(String(recipe.recipeYield).match(/(\d+)/)?.[1] || "1") : null,
          });
          totalSaved++;
        } catch { /* skip individual recipe errors */ }
      }
    } catch { /* skip source errors */ }
  }

  return NextResponse.json({ count: totalSaved, message: `Scraped ${totalSaved} recipes` });
}
