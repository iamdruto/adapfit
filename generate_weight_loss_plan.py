#!/usr/bin/env python3
"""Generate a pink sakura-themed weight loss plan PDF (March 7 – April 27, 2026)."""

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
    pdf.cell(0, 8, "March 7  -  April 27, 2026  (7 weeks)", align="C")
    pdf.ln(10)
    pdf.set_font("Helvetica", "I", 11)
    pdf.set_text_color(*TEXT_DARK)
    pdf.cell(0, 7, "Female, 27 yrs  |  Starting: 86 kg  |  Height: 163 cm  |  BMI: 32.4", align="C")
    pdf.ln(6)
    pdf.cell(0, 7, "Focus: belly & arm fat  |  Knee-friendly  |  Dog walks + upper-body strength", align="C")
    pdf.ln(12)

    # Decorative flower cluster centre
    for dx, dy, sz in [(-12, 0, 7), (12, 0, 7), (0, -10, 6), (0, 10, 6), (0, 0, 8)]:
        pdf._draw_flower(105 + dx, pdf.get_y() + 14 + dy, sz)
    pdf.ln(32)

    pdf.section_title("Your Journey at a Glance")
    pdf.body_text(
        "As a 27-year-old woman at 86 kg and 163 cm, your estimated BMR is ~1,600 kcal "
        "and sedentary TDEE is ~1,920 kcal/day. With a ~500 kcal daily deficit you can "
        "safely lose 0.5-1 kg per week -- that's 3.5-7 kg over 7 weeks. This plan "
        "builds from daily dog walks up to structured workouts, targeting stubborn "
        "belly and arm fat through cardio, strength training, and clean eating."
    )

    pdf.section_title("Guiding Principles")
    pdf.bullet("Daily target: ~1,400-1,500 kcal (adjust based on energy & hunger).")
    pdf.bullet("Protein goal: ~110-130 g/day (1.5 g/kg) to preserve muscle while cutting.")
    pdf.bullet("Walk your dog every day -- it counts! Build from 20 min to 45+ min walks.")
    pdf.bullet("ALL exercises are knee-friendly: no squats, lunges, or high-impact jumps.")
    pdf.bullet("Stay hydrated: aim for 2.5-3 L of water daily.")
    pdf.bullet("Sleep 7-9 hours every night -- recovery drives fat loss.")
    pdf.bullet("Track progress weekly (weight, waist & arm measurements, photos).")
    pdf.bullet("One flexible meal per week to stay social and sane.")

    pdf.section_title("Calorie & Macro Guidelines")
    pdf.body_text(
        "Your estimated TDEE (sedentary): ~1,920 kcal. Target intake: ~1,400-1,500 kcal.\n"
        "As activity increases, you may eat slightly more on training days.\n\n"
        "Suggested macro split:\n"
        "  - Protein: 35% (~120 g) -- chicken, fish, eggs, Greek yogurt, lentils\n"
        "  - Carbs: 35% (~120 g) -- vegetables, oats, sweet potato, fruit\n"
        "  - Fat: 30% (~47 g) -- avocado, nuts, olive oil, seeds"
    )

    # =====================================================================
    # PAGE 2-4 – Weekly Plans
    # =====================================================================
    weeks = [
        ("Week 1  (Mar 7 - 13)  ~  Get Moving (Gentle Start)", [
            ("Mon", "20-min dog walk (easy pace)", "Meal-prep day; cut sugary drinks"),
            ("Tue", "Dog walk + seated arm raises 3x10", "High-protein breakfast (eggs)"),
            ("Wed", "25-min dog walk", "Add veggies to every meal today"),
            ("Thu", "Rest / seated upper-body stretch", "Batch-cook chicken or lentils"),
            ("Fri", "Dog walk + wall push-ups 3x10", "Practice portion control"),
            ("Sat", "30-min long dog walk (explore!)", "Flexible / social meal"),
            ("Sun", "Light walk + stretch", "Meal-prep; take 'before' photos"),
        ]),
        ("Week 2  (Mar 14 - 20)  ~  Build the Habit", [
            ("Mon", "25-min brisk dog walk", "Swap white rice/bread for whole grain"),
            ("Tue", "Seated arm workout: curls+press 20min", "Greek yogurt + berries snack"),
            ("Wed", "30-min brisk dog walk", "Big salad with chicken for lunch"),
            ("Thu", "Rest / chair yoga (10 min)", "Try a new healthy recipe"),
            ("Fri", "Dog walk + chair tricep dips 3x10", "No liquid calories this week"),
            ("Sat", "35-min dog walk (pick up pace!)", "Flexible meal"),
            ("Sun", "Upper body stretch + foam roll", "Meal-prep; measure waist & arms"),
        ]),
        ("Week 3  (Mar 21 - 27)  ~  Turn It Up", [
            ("Mon", "30-min brisk dog walk", "Increase water to 3 L/day"),
            ("Tue", "Arms: wall push-ups, curls, dips 25m", "Healthy fats: nuts, avocado"),
            ("Wed", "Dog walk + seated core (crunches) 20m", "Fiber-rich lunch (lentils/beans)"),
            ("Thu", "Rest / gentle upper-body mobility", "Prep healthy snack boxes"),
            ("Fri", "Standing arm circuit + planks 25 min", "No snacking after 8 PM"),
            ("Sat", "40-min long flat walk with dog", "Flexible meal"),
            ("Sun", "Recovery dog walk", "Meal-prep; weigh in"),
        ]),
        ("Week 4  (Mar 28 - Apr 3)  ~  Halfway Check-In", [
            ("Mon", "35-min brisk dog walk", "Review calories -- adjust if stalled"),
            ("Tue", "Upper body: push-ups, band rows, curls", "Protein smoothie + greens"),
            ("Wed", "Seated HIIT arms 15m + dog walk 20m", "Eat slowly -- mindful eating"),
            ("Thu", "Rest / chair yoga (core focus)", "High-fiber dinner"),
            ("Fri", "Arms & seated core circuit (30 min)", "Hydration check: hit 3 L"),
            ("Sat", "45-min flat walk with dog", "Celebrate halfway -- flex meal!"),
            ("Sun", "Light walk + stretch", "Meal-prep; progress photos"),
        ]),
        ("Week 5  (Apr 4 - 10)  ~  Push Harder", [
            ("Mon", "35-min power walk with dog", "Try 16:8 intermittent fasting"),
            ("Tue", "Upper body + seated core (30 min)", "Protein at every meal (130g aim)"),
            ("Wed", "Seated HIIT 20m + dead bugs & planks", "Load up on leafy greens"),
            ("Thu", "25-min easy dog walk (recovery)", "Prep grab-and-go meals"),
            ("Fri", "Arm supersets: curls/press/dips 30m", "Cut processed food further"),
            ("Sat", "50-min brisk flat walk with dog", "Flexible meal"),
            ("Sun", "Stretch + foam roll upper body", "Meal-prep; weigh & measure"),
        ]),
        ("Week 6  (Apr 11 - 17)  ~  Sculpt & Tighten", [
            ("Mon", "40-min power walk with dog", "Focus on sleep: 8 hrs minimum"),
            ("Tue", "Arms & shoulders heavy (bands/wts)", "Omega-3: salmon or walnuts"),
            ("Wed", "Seated HIIT 25m + plank variations", "Season with herbs, cut sodium"),
            ("Thu", "Rest / chair yoga", "Eat the rainbow -- colorful plates"),
            ("Fri", "Full upper body + plank challenge", "Zero liquid calories"),
            ("Sat", "50-min dog walk (fastest pace yet)", "Flexible meal"),
            ("Sun", "Recovery walk + foam roll", "Meal-prep; measure waist & arms"),
        ]),
        ("Week 7  (Apr 18 - 27)  ~  Final Sprint", [
            ("Mon", "40-min power walk with dog", "Tighten portions slightly"),
            ("Tue", "Upper body strength (35 min)", "Pre-cook all lunches for week"),
            ("Wed", "Seated HIIT 25m + ab finisher", "Herbal teas to curb snacking"),
            ("Thu", "Easy dog walk (active recovery)", "Visualise your results"),
            ("Fri", "Arms & core blast (35 min)", "Celebrate non-scale victories!"),
            ("Sat", "60-min long walk with dog", "Flex meal -- you earned it"),
            ("Sun 27", "Gentle walk; reflect & plan ahead", "Transition to maintenance cals"),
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
