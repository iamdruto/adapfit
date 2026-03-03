"use client";

import { useEffect, useState, useRef, useCallback } from "react";

interface Ingredient {
  name: string;
  category: string;
}

const CATEGORY_EMOJI: Record<string, string> = {
  Protein: "🥩", Carbs: "🍚", Vegetable: "🥦", Fruit: "🍓",
  Dairy: "🧀", Pantry: "🍯", Spice: "🌶", "Nuts & Seeds": "🥜", Baking: "🎂",
};

const THRESHOLD_X = 80;
const THRESHOLD_Y = 60;

export default function SwiperClient() {
  const [ingredients, setIngredients] = useState<Ingredient[]>([]);
  const [index, setIndex] = useState(0);
  const [total, setTotal] = useState(0);
  const [swiped, setSwiped] = useState(0);
  const [swipeDir, setSwipeDir] = useState<string | null>(null);

  const cardRef = useRef<HTMLDivElement>(null);
  const swipeState = useRef({ startX: 0, startY: 0, dx: 0, dy: 0, active: false });

  useEffect(() => {
    fetch("/api/swipe")
      .then((r) => r.json())
      .then((data) => {
        setIngredients(data.ingredients);
        setTotal(data.total);
        setSwiped(data.swiped);
      });
  }, []);

  const commitSwipe = useCallback((direction: string) => {
    const item = ingredients[index];
    if (!item) return;

    const preference = direction === "right" ? "liked" : direction === "left" ? "disliked" : "maybe";

    fetch("/api/swipe", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ingredient: item.name, category: item.category, preference }),
    });

    setSwipeDir(direction);
    setTimeout(() => {
      setIndex((i) => i + 1);
      setSwiped((s) => s + 1);
      setSwipeDir(null);
    }, 300);
  }, [ingredients, index]);

  useEffect(() => {
    function handleKey(e: KeyboardEvent) {
      if (e.key === "ArrowRight") commitSwipe("right");
      else if (e.key === "ArrowLeft") commitSwipe("left");
      else if (e.key === "ArrowUp") commitSwipe("up");
    }
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [commitSwipe]);

  const remaining = ingredients.length - index;
  const progressPct = total > 0 ? ((swiped) / total) * 100 : 0;

  function onPointerDown(e: React.PointerEvent) {
    const el = cardRef.current;
    if (!el) return;
    e.preventDefault();
    (el as HTMLElement).setPointerCapture(e.pointerId);
    swipeState.current = { startX: e.clientX, startY: e.clientY, dx: 0, dy: 0, active: true };
    el.style.transition = "none";
  }

  function onPointerMove(e: React.PointerEvent) {
    if (!swipeState.current.active) return;
    const el = cardRef.current;
    if (!el) return;
    const dx = e.clientX - swipeState.current.startX;
    const dy = e.clientY - swipeState.current.startY;
    swipeState.current.dx = dx;
    swipeState.current.dy = dy;
    el.style.transform = `translateX(${dx}px) translateY(${dy}px) rotate(${dx * 0.07}deg)`;

    const stamps = el.querySelectorAll(".swipe-stamp") as NodeListOf<HTMLElement>;
    const isUp = dy < -THRESHOLD_Y / 2 && Math.abs(dy) > Math.abs(dx);
    stamps[0].style.opacity = isUp ? "0" : `${Math.min(1, Math.max(0, dx / THRESHOLD_X))}`;
    stamps[1].style.opacity = isUp ? "0" : `${Math.min(1, Math.max(0, -dx / THRESHOLD_X))}`;
    stamps[2].style.opacity = isUp ? `${Math.min(1, Math.max(0, -dy / THRESHOLD_Y))}` : "0";
  }

  function onPointerUp() {
    if (!swipeState.current.active) return;
    swipeState.current.active = false;
    const el = cardRef.current;
    if (!el) return;

    const { dx, dy } = swipeState.current;
    const isUp = dy < -THRESHOLD_Y && Math.abs(dy) > Math.abs(dx);

    if (isUp) commitSwipe("up");
    else if (dx > THRESHOLD_X) commitSwipe("right");
    else if (dx < -THRESHOLD_X) commitSwipe("left");
    else {
      el.style.transition = "transform 0.3s ease";
      el.style.transform = "";
      el.querySelectorAll<HTMLElement>(".swipe-stamp").forEach((s) => (s.style.opacity = "0"));
    }
  }

  const current = ingredients[index];
  const next1 = ingredients[index + 1];
  const next2 = ingredients[index + 2];

  return (
    <div className="swiper-container">
      <div className="swiper-progress">
        <span>{swiped} / {total} swiped</span>
        <div className="swiper-bar-track">
          <div className="swiper-bar-fill" style={{ width: `${progressPct}%` }} />
        </div>
      </div>

      <div className="swiper-stage">
        <div className="card-stack">
          {remaining <= 0 ? (
            <div className="card-empty" style={{ display: "block" }}>
              <div className="empty-state-title">All done!</div>
              <div className="empty-state-desc">You&apos;ve swiped through all ingredients.</div>
              <a href="/meals" className="btn btn-primary mt-16">Generate Meal Plan</a>
            </div>
          ) : (
            <>
              {next2 && (
                <div className="swipe-card" style={{ transform: "scale(0.92) translateY(16px)", zIndex: 8, pointerEvents: "none" }}>
                  <div className="ingredient-emoji">{CATEGORY_EMOJI[next2.category] || "🍽"}</div>
                  <div className="ingredient-name">{next2.name}</div>
                  <div className="ingredient-category">{next2.category}</div>
                </div>
              )}
              {next1 && (
                <div className="swipe-card" style={{ transform: "scale(0.96) translateY(8px)", zIndex: 9, pointerEvents: "none" }}>
                  <div className="ingredient-emoji">{CATEGORY_EMOJI[next1.category] || "🍽"}</div>
                  <div className="ingredient-name">{next1.name}</div>
                  <div className="ingredient-category">{next1.category}</div>
                </div>
              )}
              {current && (
                <div
                  ref={cardRef}
                  className="swipe-card"
                  style={{
                    zIndex: 10,
                    ...(swipeDir === "right" ? { transform: "translateX(600px) rotate(30deg)", opacity: 0, transition: "all 0.3s ease" }
                      : swipeDir === "left" ? { transform: "translateX(-600px) rotate(-30deg)", opacity: 0, transition: "all 0.3s ease" }
                      : swipeDir === "up" ? { transform: "translateY(-600px)", opacity: 0, transition: "all 0.3s ease" }
                      : {}),
                  }}
                  onPointerDown={onPointerDown}
                  onPointerMove={onPointerMove}
                  onPointerUp={onPointerUp}
                  onPointerCancel={onPointerUp}
                >
                  <div className="swipe-stamp swipe-stamp--like">YUM</div>
                  <div className="swipe-stamp swipe-stamp--skip">NOPE</div>
                  <div className="swipe-stamp swipe-stamp--maybe">MEH</div>
                  <div className="ingredient-emoji">{CATEGORY_EMOJI[current.category] || "🍽"}</div>
                  <div className="ingredient-name">{current.name}</div>
                  <div className="ingredient-category">{current.category}</div>
                </div>
              )}
            </>
          )}
        </div>

        <div className="swiper-buttons">
          <button className="swipe-btn swipe-btn--nope" onClick={() => commitSwipe("left")} title="Nope">✕</button>
          <button className="swipe-btn swipe-btn--meh" onClick={() => commitSwipe("up")} title="Meh">―</button>
          <button className="swipe-btn swipe-btn--like" onClick={() => commitSwipe("right")} title="Yum">❤</button>
        </div>
      </div>

      <div className="text-xs text-dim" style={{ textAlign: "center", marginTop: 12 }}>
        Keyboard: Arrow keys (left / right / up)
      </div>
    </div>
  );
}
