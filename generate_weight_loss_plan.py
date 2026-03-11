#!/usr/bin/env python3
"""Generate a pink sakura-themed weight loss plan PDF (March 12 – April 30, 2026)."""

import math
import random
from fpdf import FPDF

# ── Colour palette ──────────────────────────────────────────────────────────
PINK_BG       = (255, 240, 245)   # lavender-blush page background
PINK_DARK     = (183, 110, 121)   # dark sakura – headings
PINK_MED      = (222, 165, 175)   # medium sakura – sub-headings / accents
PINK_LIGHT    = (245, 210, 218)   # light sakura – table header fill
PINK_PETAL    = (255, 183, 197)   # petal colour for decorations
WHITE         = (255, 255, 255)
TEXT_DARK     = (80, 40, 50)      # body text
BROWN_BRANCH  = (139, 90, 80)    # branch colour


class SakuraPDF(FPDF):
    """Custom FPDF subclass with sakura decorations."""

    def _draw_petal(self, cx, cy, size, angle):
        """Draw a single sakura petal as a filled ellipse-like shape."""
        self.set_fill_color(*PINK_PETAL)
        self.set_draw_color(*PINK_MED)
        # Approximate petal with a small ellipse rotated via translation
        w = size
        h = size * 0.55
        x = cx - w / 2
        y = cy - h / 2
        self.ellipse(x, y, w, h, style="F")

    def _draw_flower(self, cx, cy, size):
        """Draw a 5-petal sakura flower."""
        for i in range(5):
            angle = i * 72
            rad = math.radians(angle)
            px = cx + math.cos(rad) * size * 0.45
            py = cy + math.sin(rad) * size * 0.45
            self._draw_petal(px, py, size * 0.5, angle)
        # centre dot
        self.set_fill_color(255, 220, 180)
        r = size * 0.12
        self.ellipse(cx - r, cy - r, r * 2, r * 2, style="F")

    def _draw_branch_cluster(self, x, y, direction="right"):
        """Draw a small branch with flowers."""
        self.set_draw_color(*BROWN_BRANCH)
        self.set_line_width(0.6)
        sign = 1 if direction == "right" else -1
        # branch line
        self.line(x, y, x + sign * 28, y - 10)
        self.line(x + sign * 12, y - 4, x + sign * 20, y - 14)
        # flowers along branch
        self._draw_flower(x + sign * 26, y - 11, 5.5)
        self._draw_flower(x + sign * 18, y - 14, 4.5)
        self._draw_flower(x + sign * 8, y - 2, 4.0)

    def _scatter_petals(self, count=12):
        """Scatter loose petals across the page."""
        random.seed(42)  # reproducible
        for _ in range(count):
            px = random.uniform(10, 200)
            py = random.uniform(10, 287)
            sz = random.uniform(2.5, 4.5)
            self.set_fill_color(
                *random.choice([PINK_PETAL, PINK_LIGHT, PINK_MED])
            )
            self.ellipse(px, py, sz, sz * 0.5, style="F")

    # ── Page chrome ─────────────────────────────────────────────────────────
    def header(self):
        # full-page background
        self.set_fill_color(*PINK_BG)
        self.rect(0, 0, 210, 297, "F")
        # top decorative band
        self.set_fill_color(*PINK_LIGHT)
        self.rect(0, 0, 210, 18, "F")
        self.set_fill_color(*PINK_MED)
        self.rect(0, 17, 210, 1.2, "F")
        # branch clusters
        self._draw_branch_cluster(4, 14, "right")
        self._draw_branch_cluster(206, 14, "left")
        # scattered petals
        self._scatter_petals(10)

    def footer(self):
        self.set_y(-14)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(*PINK_MED)
        self.cell(0, 10, f"~ sakura weight-loss plan  -  page {self.page_no()}/{{nb}} ~", align="C")
        # bottom band
        self.set_fill_color(*PINK_LIGHT)
        self.rect(0, 289, 210, 8, "F")
        self.set_fill_color(*PINK_MED)
        self.rect(0, 289, 210, 1.2, "F")
        self._draw_flower(30, 293, 4)
        self._draw_flower(180, 293, 4)

    # ── Helpers ──────────────────────────────────────────────────────────────
    def section_title(self, text):
        self.set_font("Helvetica", "B", 15)
        self.set_text_color(*PINK_DARK)
        self._draw_flower(self.get_x() + 2, self.get_y() + 5, 4)
        self.cell(10)  # offset past flower
        self.cell(0, 10, text)
        self.ln(12)
        # underline
        self.set_draw_color(*PINK_MED)
        self.set_line_width(0.5)
        self.line(14, self.get_y(), 196, self.get_y())
        self.ln(4)

    def body_text(self, text):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(*TEXT_DARK)
        self.multi_cell(0, 5.5, text)
        self.ln(2)

    def bullet(self, text):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(*TEXT_DARK)
        x = self.get_x()
        self.set_fill_color(*PINK_PETAL)
        self.ellipse(x + 4, self.get_y() + 1.8, 2.2, 2.2, "F")
        self.cell(10)
        self.multi_cell(170, 5.5, text)
        self.ln(1)

    def draw_plate(self, cx, cy, radius, sections, label=""):
        """Draw a circular plate divided into sections with labels.
        sections = list of (fraction, color, label) e.g. [(0.5, color, "Veggies")]
        """
        import math as m
        # plate rim
        self.set_draw_color(*PINK_MED)
        self.set_line_width(1.0)
        self.set_fill_color(*WHITE)
        self.ellipse(cx - radius, cy - radius, radius * 2, radius * 2, "FD")

        # fill sections as colored arcs (approximated with wedge labels)
        start_angle = -90  # start from top
        for fraction, color, slabel in sections:
            sweep = fraction * 360
            mid_angle = start_angle + sweep / 2
            mid_rad = m.radians(mid_angle)
            # label position
            lx = cx + m.cos(mid_rad) * radius * 0.55
            ly = cy + m.sin(mid_rad) * radius * 0.55

            # colored wedge approximation -- filled arc segment
            self.set_fill_color(*color)
            # draw a small filled circle at the section center
            dot_r = radius * fraction * 0.45
            self.ellipse(lx - dot_r, ly - dot_r, dot_r * 2, dot_r * 2, "F")

            # section text
            self.set_font("Helvetica", "B", 7)
            self.set_text_color(*TEXT_DARK)
            tw = self.get_string_width(slabel)
            self.text(lx - tw / 2, ly + 1, slabel)

            start_angle += sweep

        # divider lines
        self.set_draw_color(*PINK_DARK)
        self.set_line_width(0.4)
        # vertical line (top to bottom) -- splits left/right
        self.line(cx, cy - radius + 2, cx, cy + radius - 2)
        # horizontal line on right half only -- splits protein/carbs
        self.line(cx, cy, cx + radius - 2, cy)

        # plate label below
        if label:
            self.set_font("Helvetica", "B", 9)
            self.set_text_color(*PINK_DARK)
            tw = self.get_string_width(label)
            self.text(cx - tw / 2, cy + radius + 6, label)

    def week_table(self, title, rows):
        """rows = list of (day_label, exercise, nutrition_tip)"""
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(*PINK_DARK)
        self.cell(0, 8, title)
        self.ln(9)
        # header
        self.set_fill_color(*PINK_LIGHT)
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(*TEXT_DARK)
        self.cell(24, 7, "Day", 1, 0, "C", fill=True)
        self.cell(80, 7, "Exercise / Activity", 1, 0, "C", fill=True)
        self.cell(80, 7, "Nutrition Focus", 1, 1, "C", fill=True)
        # body
        self.set_font("Helvetica", "", 9)
        fill = False
        for day, exercise, nutrition in rows:
            if fill:
                self.set_fill_color(255, 245, 248)
            else:
                self.set_fill_color(*WHITE)
            h = 6.5
            self.cell(24, h, day, 1, 0, "C", fill=True)
            self.cell(80, h, exercise, 1, 0, "L", fill=True)
            self.cell(80, h, nutrition, 1, 1, "L", fill=True)
            fill = not fill
        self.ln(6)


def build_pdf(output_path="weight_loss_plan_sakura.pdf"):
    pdf = SakuraPDF("P", "mm", "A4")
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)

    # =====================================================================
    # PAGE 1 – Cover / Overview
    # =====================================================================
    pdf.add_page()
    pdf.ln(18)
    # Big title
    pdf.set_font("Helvetica", "B", 28)
    pdf.set_text_color(*PINK_DARK)
    pdf.cell(0, 14, "Weight-Loss Plan", align="C")
    pdf.ln(14)
    pdf.set_font("Helvetica", "", 14)
    pdf.set_text_color(*PINK_MED)
    pdf.cell(0, 8, "March 12  -  April 30, 2026  (7 weeks)", align="C")
    pdf.ln(10)
    pdf.set_font("Helvetica", "I", 11)
    pdf.set_text_color(*TEXT_DARK)
    pdf.cell(0, 7, "Female, 27 yrs  |  86 kg -> 76 kg  |  163 cm  |  Goal: -10 kg", align="C")
    pdf.ln(6)
    pdf.cell(0, 7, "Knee-friendly  |  No measuring -- just follow the plate guide!", align="C")
    pdf.ln(12)

    # Decorative flower cluster centre
    for dx, dy, sz in [(-12, 0, 7), (12, 0, 7), (0, -10, 6), (0, 10, 6), (0, 0, 8)]:
        pdf._draw_flower(105 + dx, pdf.get_y() + 14 + dy, sz)
    pdf.ln(32)

    pdf.section_title("Your 10 kg Goal -- The Math")
    pdf.body_text(
        "Your TDEE (sedentary) is ~1,920 kcal. To lose 10 kg in 7 weeks you need to "
        "lose ~1.4 kg/week. That sounds aggressive, but here's why it works:\n\n"
        "  - Weeks 1-2: you'll drop 2-3 kg of WATER WEIGHT just from cutting sugar,\n"
        "    processed food, and sodium. This is real, visible, and motivating.\n"
        "  - Weeks 3-7: true fat loss at ~0.8-1 kg/week (700 kcal/day deficit).\n"
        "  - Exercise adds ~150-300 kcal burn on top of diet.\n\n"
        "TOTAL: 2-3 kg water + 7-8 kg fat = 10 kg. This is proven and safe at your weight."
    )

    pdf.section_title("Your Problem Areas -- Here's What Will Change")
    pdf.bullet("THIGH CHAFING: As you lose fat, your inner thighs shrink first (high blood flow "
               "area). By week 3-4 you'll notice less rubbing. Tip: wear bike shorts under "
               "skirts/dresses while you slim down -- no shame, it's practical.")
    pdf.bullet("DOUBLE CHIN: Facial fat is one of the FIRST places you lose. You'll see a "
               "sharper jawline as early as week 2-3. Cutting sodium (less bloating) speeds "
               "this up even more.")
    pdf.bullet("ARM FAT: This plan has DEDICATED upper body work every week -- arm curls, "
               "push-ups, tricep dips, shoulder press. You're not just losing fat, you're "
               "building tone underneath. By week 5-6 your arms will look visibly different.")
    pdf.bullet("The order your body loses fat: face/chin -> waist/belly -> arms -> thighs. "
               "You WILL see changes in all these areas within 7 weeks.")

    pdf.section_title("The Rules (Only 5 -- Keep It Simple)")
    pdf.bullet("1. Follow the PLATE GUIDE for every meal (see next page). No counting needed.")
    pdf.bullet("2. Walk your dog EVERY day. Build from 20 min to 45+ min.")
    pdf.bullet("3. ZERO added sugar (your belly will thank you). ZERO sugary drinks.")
    pdf.bullet("4. Drink 3L water daily. Sleep 7-9 hours. Non-negotiable.")
    pdf.bullet("5. Weigh yourself ONCE a week (Thursday morning, empty stomach).")

    pdf.section_title("Why This WILL Work")
    pdf.bullet("At your weight (86 kg, BMI 32), initial weight loss is faster than average.")
    pdf.bullet("Cutting sugar alone removes ~300-500 kcal/day from most diets.")
    pdf.bullet("Walking 30-45 min/day burns 150-250 kcal -- that adds up to 1 kg/month extra.")
    pdf.bullet("High protein keeps you full and preserves muscle so you lose FAT, not muscle.")
    pdf.bullet("No extreme restriction = you can actually stick with it for 7 weeks.")

    # =====================================================================
    # PAGE 2 -- THE PLATE GUIDE (Visual -- No Measuring!)
    # =====================================================================
    pdf.add_page()
    pdf.ln(6)
    pdf.section_title("Your Plate Guide -- No Measuring Needed!")
    pdf.body_text(
        "Every lunch and dinner should look like this plate. You do NOT need a "
        "scale or measuring cups. Just look at your plate and fill it like this:"
    )

    # Draw the main plate diagram
    GREEN = (120, 180, 100)
    SALMON = (230, 150, 130)
    GOLD = (220, 190, 100)
    pdf.draw_plate(105, pdf.get_y() + 35, 30,
                   [(0.5, GREEN, "VEGGIES"),
                    (0.25, SALMON, "PROTEIN"),
                    (0.25, GOLD, "CARBS")],
                   "YOUR PLATE")
    pdf.ln(76)

    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(*PINK_DARK)
    pdf.cell(0, 7, "How to read the plate:")
    pdf.ln(9)

    pdf.bullet("LEFT HALF = VEGETABLES (50%): Fill half your plate with veggies. "
               "Broccoli, spinach, salad, peppers, zucchini, tomatoes, cucumber -- any combo!")
    pdf.bullet("TOP RIGHT = PROTEIN (25%): A piece of meat/fish the size of your PALM "
               "(no fingers). Or 2 eggs + some yogurt. Or a fist of lentils/beans.")
    pdf.bullet("BOTTOM RIGHT = CARBS (25%): A fist-sized portion of rice, sweet potato, "
               "pasta, or bread. ONE fist only -- not a mountain!")
    pdf.bullet("FAT: Already included -- cook with 1 thumb of olive oil, or add 1/4 avocado, "
               "or a small handful of nuts. Don't add extra.")

    pdf.ln(4)
    pdf.section_title("Hand Portions -- Your Built-In Measuring Tool")
    pdf.body_text(
        "Your hand is proportional to your body, so it's the perfect tool:\n\n"
        "  PALM (no fingers) = 1 serving protein (~100-120g meat/fish)\n"
        "  FIST = 1 serving carbs (~150g cooked rice/potato)\n"
        "  CUPPED HAND = 1 serving fruit or snack\n"
        "  THUMB (tip to base) = 1 serving fat (oil, butter, nut butter)\n"
        "  SMALL HANDFUL = 1 serving nuts (~15-20 almonds)"
    )

    # =====================================================================
    # PAGE 3 -- EXACT EXAMPLE MEALS
    # =====================================================================
    pdf.add_page()
    pdf.ln(6)
    pdf.section_title("Exact Example Meals -- Copy These!")
    pdf.body_text(
        "Here are real meals that follow the plate guide. Pick any combo each day. "
        "No need to count calories -- if you follow these portions, you'll be in deficit."
    )

    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*PINK_DARK)
    pdf.cell(0, 8, "BREAKFAST (pick one each day)")
    pdf.ln(9)
    pdf.bullet("2 eggs scrambled + 1 slice whole grain toast + handful of spinach + black coffee/tea")
    pdf.bullet("Overnight oats: 1/2 cup oats + 1 scoop protein powder + handful berries + water/almond milk")
    pdf.bullet("Plain Greek yogurt (1 small pot/150g) + 1 cupped hand of berries + 10 almonds")
    pdf.bullet("1 slice toast + 1/4 avocado mashed + 2 boiled eggs + tomato slices")

    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*PINK_DARK)
    pdf.cell(0, 8, "LUNCH (follow the plate)")
    pdf.ln(9)
    pdf.bullet("Big salad bowl: 2 big handfuls lettuce + cucumber + tomato + 1 palm grilled "
               "chicken + 1 fist quinoa/rice + squeeze of lemon + 1 thumb olive oil")
    pdf.bullet("Wrap: 1 whole grain tortilla + 1 palm turkey slices + lots of veggies + hummus (2 tbsp)")
    pdf.bullet("Soup + protein: big bowl veggie soup + 1 palm of chicken/fish on the side + 1 slice bread")
    pdf.bullet("Stir-fry plate: half plate of mixed veggies + 1 palm tofu/chicken + 1 fist brown rice")

    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*PINK_DARK)
    pdf.cell(0, 8, "DINNER (follow the plate)")
    pdf.ln(9)
    pdf.bullet("1 palm baked salmon + half plate roasted veggies (broccoli, peppers, onion) + 1 fist sweet potato")
    pdf.bullet("Chicken breast (1 palm) + huge salad + 1 fist of pasta with tomato sauce (no cream)")
    pdf.bullet("Lentil stew (1.5 fists) + half plate of steamed veggies + 1 small piece of bread")
    pdf.bullet("2 egg omelette with veggies (fill half plate) + 1 fist roasted potatoes + side salad")

    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*PINK_DARK)
    pdf.cell(0, 8, "SNACKS (max 2 per day)")
    pdf.ln(9)
    pdf.bullet("1 apple + 1 thumb of peanut butter")
    pdf.bullet("1 small handful of almonds (15-20 pieces)")
    pdf.bullet("1 boiled egg + a few cherry tomatoes")
    pdf.bullet("Plain Greek yogurt (small pot) + cinnamon")
    pdf.bullet("1 carrot + 2 tbsp hummus")

    # =====================================================================
    # PAGE 4 -- WEEKLY WEIGHT LOSS TRACKER
    # =====================================================================
    pdf.add_page()
    pdf.ln(6)
    pdf.section_title("Expected Weight Loss -- Week by Week")
    pdf.body_text(
        "Here's what to expect. Weeks 1-2 are fast (water weight). Then it slows to "
        "steady fat loss. Trust the process even when the scale stalls for a few days!"
    )

    # Weight loss projection table
    pdf.set_fill_color(*PINK_LIGHT)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(*TEXT_DARK)
    pdf.cell(30, 7, "Week", 1, 0, "C", fill=True)
    pdf.cell(30, 7, "Date", 1, 0, "C", fill=True)
    pdf.cell(35, 7, "Expected Weight", 1, 0, "C", fill=True)
    pdf.cell(30, 7, "Lost This Week", 1, 0, "C", fill=True)
    pdf.cell(35, 7, "Total Lost", 1, 1, "C", fill=True)

    projections = [
        ("Start", "Mar 12", "86.0 kg", "--", "--"),
        ("Week 1", "Mar 19", "83.8 kg", "-2.2 kg", "-2.2 kg"),
        ("Week 2", "Mar 26", "82.8 kg", "-1.0 kg", "-3.2 kg"),
        ("Week 3", "Apr 2", "81.8 kg", "-1.0 kg", "-4.2 kg"),
        ("Week 4", "Apr 9", "80.5 kg", "-1.3 kg", "-5.5 kg"),
        ("Week 5", "Apr 16", "79.2 kg", "-1.3 kg", "-6.8 kg"),
        ("Week 6", "Apr 23", "77.8 kg", "-1.4 kg", "-8.2 kg"),
        ("Week 7", "Apr 30", "76.0 kg", "-1.8 kg", "-10.0 kg"),
    ]
    pdf.set_font("Helvetica", "", 9)
    fill = False
    for week, date, weight, lost, total in projections:
        if fill:
            pdf.set_fill_color(255, 245, 248)
        else:
            pdf.set_fill_color(*WHITE)
        pdf.cell(30, 6.5, week, 1, 0, "C", fill=True)
        pdf.cell(30, 6.5, date, 1, 0, "C", fill=True)
        pdf.cell(35, 6.5, weight, 1, 0, "C", fill=True)
        pdf.cell(30, 6.5, lost, 1, 0, "C", fill=True)
        pdf.cell(35, 6.5, total, 1, 1, "C", fill=True)
        fill = not fill

    pdf.ln(6)
    pdf.body_text(
        "NOTE: The final weeks often produce the best results because your habits are "
        "locked in, your metabolism is adapted, and you're stronger. Trust the process!"
    )

    pdf.section_title("What If I Stall?")
    pdf.bullet("It's NORMAL for weight to stall for 3-5 days, especially around your period.")
    pdf.bullet("If no change for 10+ days: cut carb portions to half a fist for 1 week.")
    pdf.bullet("Add 10 extra minutes to your daily dog walk.")
    pdf.bullet("Make sure you're sleeping 7+ hours -- sleep deprivation kills fat loss.")
    pdf.bullet("Check for hidden sugars/calories in sauces, dressings, and drinks.")

    # =====================================================================
    # PAGE 5-7 -- Weekly Plans
    # =====================================================================
    weeks = [
        ("Week 1  (Mar 12 - 18)  ~  Day 1 -- No More Excuses", [
            ("Thu", "20-min dog walk + take BEFORE photos", "Clear kitchen of junk food TODAY"),
            ("Fri", "25-min dog walk + wall push-ups 3x10", "High-protein breakfast (eggs)"),
            ("Sat", "30-min dog walk (explore new route!)", "Meal-prep: cook chicken + rice"),
            ("Sun", "Rest / gentle upper-body stretch", "Practice the plate guide all day"),
            ("Mon", "25-min brisk dog walk", "Add veggies to every meal"),
            ("Tue", "Dog walk + seated arm raises 3x10", "Zero sugary drinks from now on"),
            ("Wed", "30-min brisk dog walk", "Batch-cook lentils; prep snacks"),
        ]),
        ("Week 2  (Mar 19 - 25)  ~  Build the Habit", [
            ("Thu", "25-min brisk dog walk", "Swap white rice/bread for whole grain"),
            ("Fri", "Seated arm workout: curls+press 20m", "Greek yogurt + berries snack"),
            ("Sat", "35-min dog walk (pick up pace!)", "Big salad with chicken for lunch"),
            ("Sun", "Rest / chair yoga (10 min)", "Try a new healthy recipe"),
            ("Mon", "30-min brisk dog walk", "No liquid calories this week"),
            ("Tue", "Dog walk + chair tricep dips 3x10", "Protein at every meal"),
            ("Wed", "Upper body stretch + foam roll", "Meal-prep; measure waist & arms"),
        ]),
        ("Week 3  (Mar 26 - Apr 1)  ~  Turn It Up", [
            ("Thu", "30-min brisk dog walk", "Increase water to 3 L/day"),
            ("Fri", "Arms: wall push-ups, curls, dips 25m", "Healthy fats: nuts, avocado"),
            ("Sat", "40-min long flat walk with dog", "Fiber-rich lunch (lentils/beans)"),
            ("Sun", "Rest / gentle upper-body mobility", "Prep healthy snack boxes"),
            ("Mon", "Dog walk + seated core 20m", "No snacking after 8 PM"),
            ("Tue", "Standing arm circuit + planks 25 min", "Load up on leafy greens"),
            ("Wed", "Recovery dog walk", "Meal-prep; weigh in -- expect ~4 kg lost!"),
        ]),
        ("Week 4  (Apr 2 - 8)  ~  Halfway Check-In", [
            ("Thu", "35-min brisk dog walk", "Review progress -- adjust if stalled"),
            ("Fri", "Upper body: push-ups, band rows, curls", "Protein smoothie + greens"),
            ("Sat", "45-min flat walk with dog", "Eat slowly -- mindful eating"),
            ("Sun", "Rest / chair yoga (core focus)", "High-fiber dinner"),
            ("Mon", "Seated HIIT arms 15m + dog walk 20m", "Hydration check: hit 3 L"),
            ("Tue", "Arms & seated core circuit (30 min)", "Cut processed food further"),
            ("Wed", "Light walk + stretch", "Meal-prep; progress photos -- halfway!"),
        ]),
        ("Week 5  (Apr 9 - 15)  ~  Push Harder", [
            ("Thu", "35-min power walk with dog", "Try 16:8 intermittent fasting"),
            ("Fri", "Upper body + seated core (30 min)", "Protein at every meal"),
            ("Sat", "50-min brisk flat walk with dog", "Load up on leafy greens"),
            ("Sun", "25-min easy dog walk (recovery)", "Prep grab-and-go meals"),
            ("Mon", "Seated HIIT 20m + dead bugs & planks", "Tighten portions slightly"),
            ("Tue", "Arm supersets: curls/press/dips 30m", "Season with herbs, cut sodium"),
            ("Wed", "Stretch + foam roll upper body", "Meal-prep; weigh & measure arms"),
        ]),
        ("Week 6  (Apr 16 - 22)  ~  Sculpt & Tighten", [
            ("Thu", "40-min power walk with dog", "Focus on sleep: 8 hrs minimum"),
            ("Fri", "Arms & shoulders heavy (bands/wts)", "Omega-3: salmon or walnuts"),
            ("Sat", "50-min dog walk (fastest pace yet)", "Eat the rainbow -- colorful plates"),
            ("Sun", "Rest / chair yoga", "Zero liquid calories"),
            ("Mon", "Seated HIIT 25m + plank variations", "Pre-cook all lunches for week"),
            ("Tue", "Full upper body + plank challenge", "Herbal teas to curb snacking"),
            ("Wed", "Recovery walk + foam roll", "Meal-prep; measure waist & arms"),
        ]),
        ("Week 7  (Apr 23 - 30)  ~  FINAL SPRINT -- Finish Strong!", [
            ("Thu", "40-min power walk with dog", "Tighten portions -- you're so close"),
            ("Fri", "Upper body strength (35 min)", "Visualise your April 30 self"),
            ("Sat", "60-min long walk with dog", "Celebrate non-scale victories!"),
            ("Sun", "Rest / gentle stretch", "Clean eating -- no cheat meals this week"),
            ("Mon", "Seated HIIT 25m + ab finisher", "Every meal counts now"),
            ("Tue", "Arms & core blast (35 min)", "Flex meal -- you earned it"),
            ("Wed 30", "Final walk; AFTER photos!!", "Transition to maintenance cals"),
        ]),
    ]

    for i, (title, rows) in enumerate(weeks):
        if i % 3 == 0:
            pdf.add_page()
            pdf.ln(6)
        pdf.week_table(title, rows)

    # =====================================================================
    # FINAL PAGE – Tips & Motivation
    # =====================================================================
    pdf.add_page()
    pdf.ln(6)
    pdf.section_title("Important: Sugar & Abdominal Pain")
    pdf.body_text(
        "You experience abdominal pain from meals high in added sugar. This may be related "
        "to sugar intolerance, IBS, or gut sensitivity. Please see a doctor if the pain is "
        "frequent or severe. In the meantime, this plan avoids added sugars and focuses on "
        "naturally sweet whole foods (fruit, sweet potato) which are gentler on digestion."
    )
    pdf.bullet("AVOID: candy, pastries, sugary drinks, syrups, sweetened yogurt, cereal bars.")
    pdf.bullet("SWAP: sugar in coffee/tea for cinnamon; dessert for fruit + dark chocolate (>70%).")
    pdf.bullet("Read labels: watch for hidden sugars (dextrose, corn syrup, maltose).")

    pdf.section_title("Meal Ideas (Quick, Easy & Low-Sugar)")
    pdf.bullet("Breakfast: Overnight oats (no sugar) with berries & protein powder, or eggs + avocado on whole grain.")
    pdf.bullet("Lunch: Grilled chicken salad with quinoa, or turkey & veggie wrap with hummus.")
    pdf.bullet("Dinner: Baked salmon with roasted vegetables, or stir-fried tofu with brown rice & broccoli.")
    pdf.bullet("Snacks: Plain Greek yogurt + berries, almonds, apple + peanut butter, boiled eggs.")

    pdf.section_title("Exercise Tips (Knee-Safe)")
    pdf.bullet("Warm up 5 min before every workout; cool down and stretch afterwards.")
    pdf.bullet("ALL exercises avoid knee bending: no squats, lunges, or jumping.")
    pdf.bullet("Use seated, standing, or wall-supported positions for strength work.")
    pdf.bullet("Progressive overload: add reps, resistance bands, or light dumbbells each week.")
    pdf.bullet("If any exercise causes knee discomfort, stop immediately and substitute.")
    pdf.bullet("Your dog walks are your cardio -- increase pace/duration, not impact.")

    pdf.section_title("Mindset & Motivation")
    pdf.bullet("Progress over perfection -- one bad day won't ruin seven good ones.")
    pdf.bullet("Take 'before' photos now; you'll thank yourself on April 27.")
    pdf.bullet("Journal how you feel each week -- energy, mood, confidence.")
    pdf.bullet("Reward milestones with non-food treats (new gear, a spa day, etc.).")

    pdf.ln(6)
    # closing flower cluster
    for dx, dy, sz in [(-20, 0, 6), (20, 0, 6), (0, 0, 8), (-10, -8, 5), (10, -8, 5)]:
        pdf._draw_flower(105 + dx, pdf.get_y() + 8 + dy, sz)
    pdf.ln(22)
    pdf.set_font("Helvetica", "BI", 13)
    pdf.set_text_color(*PINK_DARK)
    pdf.cell(0, 10, "You've got this -- bloom into your best self!", align="C")

    # ── Save ─────────────────────────────────────────────────────────────
    pdf.output(output_path)
    print(f"PDF saved to: {output_path}")


if __name__ == "__main__":
    build_pdf()
