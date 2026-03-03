"""Schema.org Recipe scraper — extracts real recipes from food blogs."""

import json
import logging
import re
from html.parser import HTMLParser

import httpx

from . import db

log = logging.getLogger("adapfit.scraper")

# Target blogs with Schema.org Recipe markup
SOURCES = [
    {"base": "https://www.skinnytaste.com", "sitemap_index": "https://www.skinnytaste.com/sitemap_index.xml"},
    {"base": "https://minimalistbaker.com", "sitemap_index": "https://minimalistbaker.com/sitemap_index.xml"},
    {"base": "https://www.budgetbytes.com", "sitemap_index": "https://www.budgetbytes.com/sitemap_index.xml"},
]

HEADERS = {
    "User-Agent": "AdapFit/1.0 (recipe indexer)",
    "Accept": "text/html",
}


def _extract_json_ld(html: str) -> list[dict]:
    """Extract all JSON-LD blocks from HTML."""
    results = []
    for match in re.finditer(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html, re.DOTALL):
        try:
            data = json.loads(match.group(1))
            if isinstance(data, list):
                results.extend(data)
            else:
                results.append(data)
        except json.JSONDecodeError:
            continue
    return results


def _is_recipe_type(item: dict) -> bool:
    """Check if a JSON-LD item is a Recipe (handles @type as str or list)."""
    t = item.get("@type")
    if t == "Recipe":
        return True
    if isinstance(t, list) and "Recipe" in t:
        return True
    return False


def _find_recipe(json_ld_blocks: list[dict]) -> dict | None:
    """Find the Recipe object in JSON-LD blocks."""
    for block in json_ld_blocks:
        if _is_recipe_type(block):
            return block
        # Sometimes wrapped in @graph
        if "@graph" in block:
            for item in block["@graph"]:
                if _is_recipe_type(item):
                    return item
    return None


def _parse_duration(iso: str) -> int | None:
    """Parse ISO 8601 duration (PT30M, PT1H30M) to minutes."""
    if not iso:
        return None
    match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?', iso)
    if not match:
        return None
    hours = int(match.group(1) or 0)
    mins = int(match.group(2) or 0)
    return hours * 60 + mins


def _strip_html(text: str) -> str:
    """Remove HTML tags from text."""
    if not text:
        return ""
    return re.sub(r'<[^>]+>', '', str(text)).strip()


def _parse_ingredients(raw: list) -> list[str]:
    """Parse ingredients from various formats."""
    result = []
    for item in raw:
        if isinstance(item, str):
            result.append(_strip_html(item))
        elif isinstance(item, dict):
            result.append(_strip_html(item.get("text", str(item))))
    return result


def _parse_instructions(raw) -> list[str]:
    """Parse instructions from various formats."""
    if isinstance(raw, str):
        return [_strip_html(raw)]
    result = []
    for item in raw:
        if isinstance(item, str):
            result.append(_strip_html(item))
        elif isinstance(item, dict):
            text = item.get("text", "")
            if text:
                result.append(_strip_html(text))
    return result


def scrape_recipe(url: str) -> dict | None:
    """Scrape a single recipe page and return structured data."""
    try:
        resp = httpx.get(url, headers=HEADERS, timeout=15, follow_redirects=True)
        resp.raise_for_status()
    except Exception as e:
        log.warning("Failed to fetch %s: %s", url, e)
        return None

    json_ld = _extract_json_ld(resp.text)
    recipe = _find_recipe(json_ld)
    if not recipe:
        return None

    ingredients = _parse_ingredients(recipe.get("recipeIngredient", []))
    instructions = _parse_instructions(recipe.get("recipeInstructions", []))

    if not ingredients or not instructions:
        return None

    prep_time = _parse_duration(recipe.get("prepTime"))
    cook_time = _parse_duration(recipe.get("cookTime"))
    total_time = _parse_duration(recipe.get("totalTime"))
    if not total_time and prep_time and cook_time:
        total_time = prep_time + cook_time

    # Extract calories from nutrition
    calories = None
    nutrition = recipe.get("nutrition", {})
    if nutrition:
        cal_str = nutrition.get("calories", "")
        if cal_str:
            cal_match = re.search(r'(\d+)', str(cal_str))
            if cal_match:
                calories = int(cal_match.group(1))

    servings = None
    yield_str = recipe.get("recipeYield", "")
    if yield_str:
        yield_match = re.search(r'(\d+)', str(yield_str))
        if yield_match:
            servings = int(yield_match.group(1))

    # Extract image URL
    image_url = None
    raw_image = recipe.get("image")
    if isinstance(raw_image, str):
        image_url = raw_image
    elif isinstance(raw_image, list) and raw_image:
        first = raw_image[0]
        image_url = first if isinstance(first, str) else first.get("url") if isinstance(first, dict) else None
    elif isinstance(raw_image, dict):
        image_url = raw_image.get("url")

    return {
        "title": _strip_html(recipe.get("name", "")),
        "source": "scraped",
        "source_url": url,
        "image_url": image_url,
        "ingredients": json.dumps(ingredients),
        "directions": json.dumps(instructions),
        "prep_time_min": prep_time,
        "cook_time_min": cook_time,
        "total_time_min": total_time,
        "ingredient_count": len(ingredients),
        "calories": calories,
        "servings": servings,
    }


def _fetch_sitemap(url: str) -> list[str]:
    """Fetch a single sitemap XML and return all <loc> URLs."""
    try:
        resp = httpx.get(url, headers=HEADERS, timeout=15, follow_redirects=True)
        resp.raise_for_status()
    except Exception as e:
        log.warning("Failed to fetch sitemap %s: %s", url, e)
        return []
    return re.findall(r'<loc>(https?://[^<]+)</loc>', resp.text)


def scrape_sitemap_urls(sitemap_index_url: str, limit: int = 50) -> list[str]:
    """Discover post sitemaps from index, then collect recipe-like URLs."""
    index_urls = _fetch_sitemap(sitemap_index_url)

    # Find all post-sitemap sub-sitemaps
    post_sitemaps = [u for u in index_urls if "post-sitemap" in u]
    if not post_sitemaps:
        # Fallback: treat the URL itself as a direct sitemap
        post_sitemaps = [sitemap_index_url]

    all_urls = []
    for sm in post_sitemaps:
        all_urls.extend(_fetch_sitemap(sm))

    # Filter out non-recipe pages
    skip = ["/category/", "/tag/", "/page/", "/author/", "/sitemap", "/feed/"]
    recipe_urls = [u for u in all_urls if not any(x in u for x in skip)]

    # Shuffle to get variety (don't just take the oldest posts)
    import random
    random.shuffle(recipe_urls)
    return recipe_urls[:limit]


def scrape_source(source: dict, limit: int = 30) -> int:
    """Scrape recipes from a single source. Returns count of recipes saved."""
    urls = scrape_sitemap_urls(source["sitemap_index"], limit=limit)
    log.info("Found %d URLs from %s", len(urls), source["base"])

    count = 0
    for url in urls:
        recipe = scrape_recipe(url)
        if not recipe:
            continue

        # Filter: quick + simple
        total_time = recipe.get("total_time_min")
        ingredient_count = recipe.get("ingredient_count", 0)
        if total_time and total_time > 45:  # Be a bit generous
            continue
        if ingredient_count > 12:  # Be a bit generous
            continue

        # Save to DB
        with db.connect() as conn:
            # Skip duplicates
            existing = conn.execute(
                "SELECT id FROM recipes WHERE source_url=?", (recipe["source_url"],)
            ).fetchone()
            if existing:
                continue

            conn.execute(
                """INSERT INTO recipes
                   (title, source, source_url, image_url, ingredients, directions,
                    prep_time_min, cook_time_min, total_time_min,
                    ingredient_count, calories, servings)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (recipe["title"], recipe["source"], recipe["source_url"],
                 recipe.get("image_url"),
                 recipe["ingredients"], recipe["directions"],
                 recipe["prep_time_min"], recipe["cook_time_min"], recipe["total_time_min"],
                 recipe["ingredient_count"], recipe["calories"], recipe["servings"]),
            )
            count += 1

    log.info("Saved %d recipes from %s", count, source["base"])
    return count


def scrape_all(limit_per_source: int = 30) -> int:
    """Scrape all configured sources. Returns total recipes saved."""
    total = 0
    for source in SOURCES:
        try:
            total += scrape_source(source, limit=limit_per_source)
        except Exception as e:
            log.error("Failed to scrape %s: %s", source["base"], e)
    log.info("Total recipes scraped: %d", total)
    return total
