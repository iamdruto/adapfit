from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent.parent.parent
load_dotenv(BASE_DIR / ".env.local")

DB_PATH = BASE_DIR / "adapfit.db"
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
DATA_DIR = BASE_DIR / "data"

# API keys
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY", "")
OURA_TOKEN = os.environ.get("OURA_TOKEN", "")
OURA_CLIENT_ID = os.environ.get("OURA_CLIENT_ID", "")
OURA_CLIENT_SECRET = os.environ.get("OURA_CLIENT_SECRET", "")

# Models
GEMINI_MODEL = "gemini-2.5-flash"

# Exercise knee-bend keyword patterns — exercises matching these are flagged
KNEE_BEND_PATTERNS = [
    "squat", "lunge", "lunges", "leg press", "leg extension", "leg curl",
    "step-up", "step up", "box jump", "burpee", "pistol", "wall sit",
    "thigh", "hack squat", "sissy squat", "split squat", "goblet squat",
    "front squat", "back squat", "sumo squat", "jump squat",
    "curtsy", "bulgarian", "knee raise", "mountain climber",
    "thruster", "clean and jerk", "snatch", "power clean",
]

# Instruction-level knee-bend phrases
KNEE_BEND_INSTRUCTION_PHRASES = [
    "bend your knee", "bend your knees", "bend the knee", "bend the knees",
    "knee bent", "knees bent", "squat position", "squat down",
    "lunge position", "lunge forward", "lunge back",
    "lower your body by bending", "drop into a squat",
]

# King Kullen store sections
STORE_SECTIONS = {
    "Produce": ["apple", "banana", "orange", "lemon", "lime", "avocado", "tomato",
                 "onion", "garlic", "ginger", "potato", "sweet potato", "broccoli",
                 "spinach", "kale", "lettuce", "cucumber", "zucchini", "bell pepper",
                 "pepper", "carrot", "celery", "mushroom", "corn", "green bean",
                 "asparagus", "cauliflower", "cabbage", "eggplant", "jalapeno",
                 "cilantro", "parsley", "basil", "mint", "scallion", "green onion",
                 "berry", "berries", "strawberry", "blueberry", "raspberry", "grape",
                 "mango", "pineapple", "peach", "pear", "watermelon", "melon"],
    "Meat & Poultry": ["chicken", "beef", "pork", "turkey", "steak", "ground beef",
                        "ground turkey", "bacon", "sausage", "ham", "lamb", "veal",
                        "ground pork", "chicken breast", "chicken thigh", "drumstick"],
    "Seafood": ["salmon", "shrimp", "tuna", "cod", "tilapia", "crab", "lobster",
                 "scallop", "fish", "anchovy", "sardine", "mahi", "halibut", "trout"],
    "Dairy & Eggs": ["milk", "cheese", "yogurt", "butter", "cream", "egg", "eggs",
                      "cream cheese", "sour cream", "cottage cheese", "mozzarella",
                      "parmesan", "cheddar", "feta", "ricotta", "greek yogurt",
                      "heavy cream", "whipping cream", "half and half"],
    "Bakery & Bread": ["bread", "tortilla", "pita", "bun", "roll", "bagel",
                        "english muffin", "naan", "wrap", "croissant"],
    "Pasta & Grains": ["pasta", "rice", "quinoa", "oats", "oatmeal", "couscous",
                        "barley", "noodle", "spaghetti", "penne", "macaroni",
                        "farro", "bulgur", "brown rice", "white rice", "ramen"],
    "Canned & Jarred": ["canned tomato", "tomato sauce", "tomato paste", "salsa",
                         "canned bean", "chickpea", "black bean", "kidney bean",
                         "coconut milk", "broth", "stock", "canned corn",
                         "canned tuna", "marinara", "pesto"],
    "Condiments & Sauces": ["soy sauce", "hot sauce", "ketchup", "mustard",
                             "mayo", "mayonnaise", "vinegar", "olive oil",
                             "vegetable oil", "sesame oil", "coconut oil",
                             "worcestershire", "sriracha", "teriyaki",
                             "ranch", "bbq sauce", "honey", "maple syrup",
                             "salad dressing", "tahini", "hummus"],
    "Spices & Seasonings": ["salt", "pepper", "cumin", "paprika", "chili powder",
                             "oregano", "thyme", "rosemary", "cinnamon",
                             "nutmeg", "turmeric", "cayenne", "garlic powder",
                             "onion powder", "italian seasoning", "bay leaf",
                             "red pepper flakes", "curry powder", "garam masala",
                             "smoked paprika", "dill", "coriander"],
    "Baking": ["flour", "sugar", "brown sugar", "baking powder", "baking soda",
                "vanilla extract", "cocoa powder", "chocolate chips",
                "cornstarch", "yeast", "powdered sugar", "almond flour"],
    "Frozen": ["frozen vegetable", "frozen fruit", "frozen pizza", "ice cream",
                "frozen berries", "frozen corn", "frozen peas", "frozen shrimp"],
    "Snacks & Nuts": ["peanut butter", "almond butter", "almond", "walnut",
                       "pecan", "cashew", "peanut", "pistachio", "sunflower seed",
                       "chia seed", "flaxseed", "granola", "protein bar",
                       "dried fruit", "raisin", "coconut flake"],
    "Beverages": ["coffee", "tea", "juice", "water", "soda", "wine",
                   "beer", "almond milk", "oat milk", "soy milk"],
}
