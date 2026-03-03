import { auth } from "@/lib/auth";
import { redirect } from "next/navigation";
import { getRecipes } from "@/lib/db";
import RecipesClient from "./RecipesClient";

export default async function RecipesPage() {
  const session = await auth();
  if (!session?.user?.id) redirect("/login");

  const recipes = await getRecipes(200);

  return (
    <div>
      <div className="page-header">
        <div className="flex justify-between items-center">
          <div>
            <div className="page-title">Recipes</div>
            <div className="page-subtitle">{recipes.length} recipes</div>
          </div>
        </div>
      </div>
      <RecipesClient initialRecipes={recipes as Array<Record<string, unknown>>} />
    </div>
  );
}
