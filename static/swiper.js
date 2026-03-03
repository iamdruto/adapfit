// ===== AdapFit Food Swiper =====

const State = {
  ingredients: [],
  index: 0,
  total: 0,
  swiped: 0,
};

const THRESHOLD_X = 80;
const THRESHOLD_Y = 60;
let swipe = { startX: 0, startY: 0, dx: 0, dy: 0, active: false, el: null };

const CATEGORY_EMOJI = {
  Protein: "\u{1F969}",
  Carbs: "\u{1F35A}",
  Vegetable: "\u{1F966}",
  Fruit: "\u{1F353}",
  Dairy: "\u{1F9C0}",
  Pantry: "\u{1F36F}",
  Spice: "\u{1F336}",
  "Nuts & Seeds": "\u{1F95C}",
  Baking: "\u{1F382}",
};

// ===== Init =====
document.addEventListener("DOMContentLoaded", async () => {
  await fetchIngredients();
  renderCardStack();
  setupKeyboard();
});

async function fetchIngredients() {
  const resp = await fetch("/api/swipe/ingredients");
  const data = await resp.json();
  State.ingredients = data.ingredients;
  State.total = data.total;
  State.swiped = data.swiped;
  State.index = 0;
  updateProgress();
}

function updateProgress() {
  const el = document.getElementById("swipe-progress");
  if (el) {
    const done = State.swiped;
    const total = State.total;
    el.textContent = `${done} / ${total} swiped`;
    const bar = document.getElementById("swipe-bar");
    if (bar) bar.style.width = `${(done / total) * 100}%`;
  }
}

// ===== Card Stack =====
function renderCardStack() {
  const stack = document.getElementById("card-stack");
  if (!stack) return;

  stack.querySelectorAll(".swipe-card").forEach(el => el.remove());

  const remaining = State.ingredients.length - State.index;
  const emptyEl = stack.querySelector(".card-empty");

  if (remaining <= 0) {
    if (emptyEl) emptyEl.style.display = "block";
    return;
  }
  if (emptyEl) emptyEl.style.display = "none";

  const count = Math.min(3, remaining);
  for (let i = count - 1; i >= 0; i--) {
    const item = State.ingredients[State.index + i];
    const el = createCardElement(item, i);
    stack.appendChild(el);
  }

  const topCard = stack.querySelector('[data-depth="0"]');
  if (topCard) attachSwipeHandlers(topCard);
}

function createCardElement(item, depth) {
  const el = document.createElement("div");
  el.className = "swipe-card";
  el.dataset.depth = depth;
  el.dataset.name = item.name;

  const emoji = CATEGORY_EMOJI[item.category] || "\u{1F37D}";
  const scale = 1 - depth * 0.04;
  const translateY = depth * 8;

  el.style.transform = `scale(${scale}) translateY(${translateY}px)`;
  el.style.zIndex = 10 - depth;
  if (depth > 0) el.style.pointerEvents = "none";

  el.innerHTML = `
    <div class="swipe-stamp swipe-stamp--like">YUM</div>
    <div class="swipe-stamp swipe-stamp--skip">NOPE</div>
    <div class="swipe-stamp swipe-stamp--maybe">MEH</div>
    <div class="ingredient-emoji">${emoji}</div>
    <div class="ingredient-name">${esc(item.name)}</div>
    <div class="ingredient-category">${esc(item.category)}</div>
  `;
  return el;
}

function esc(str) {
  const d = document.createElement("div");
  d.textContent = str;
  return d.innerHTML;
}

// ===== Swipe Engine =====
function attachSwipeHandlers(el) {
  el.addEventListener("pointerdown", onPointerDown);
}

function onPointerDown(e) {
  const el = e.currentTarget;
  e.preventDefault();
  el.setPointerCapture(e.pointerId);
  swipe = { startX: e.clientX, startY: e.clientY, dx: 0, dy: 0, active: true, el };
  el.style.transition = "none";
  el.addEventListener("pointermove", onPointerMove);
  el.addEventListener("pointerup", onPointerUp);
  el.addEventListener("pointercancel", onPointerUp);
}

function onPointerMove(e) {
  if (!swipe.active) return;
  swipe.dx = e.clientX - swipe.startX;
  swipe.dy = e.clientY - swipe.startY;

  const rot = swipe.dx * 0.07;
  swipe.el.style.transform = `translateX(${swipe.dx}px) translateY(${swipe.dy}px) rotate(${rot}deg)`;

  const like = swipe.el.querySelector(".swipe-stamp--like");
  const skip = swipe.el.querySelector(".swipe-stamp--skip");
  const maybe = swipe.el.querySelector(".swipe-stamp--maybe");

  const isUpSwipe = swipe.dy < -THRESHOLD_Y / 2 && Math.abs(swipe.dy) > Math.abs(swipe.dx);
  if (isUpSwipe) {
    if (like) like.style.opacity = 0;
    if (skip) skip.style.opacity = 0;
    if (maybe) maybe.style.opacity = Math.min(1, Math.max(0, -swipe.dy / THRESHOLD_Y));
  } else {
    if (maybe) maybe.style.opacity = 0;
    if (like) like.style.opacity = Math.min(1, Math.max(0, swipe.dx / THRESHOLD_X));
    if (skip) skip.style.opacity = Math.min(1, Math.max(0, -swipe.dx / THRESHOLD_X));
  }
}

function onPointerUp() {
  if (!swipe.active) return;
  swipe.active = false;

  const el = swipe.el;
  el.removeEventListener("pointermove", onPointerMove);
  el.removeEventListener("pointerup", onPointerUp);
  el.removeEventListener("pointercancel", onPointerUp);

  const isUpSwipe = swipe.dy < -THRESHOLD_Y && Math.abs(swipe.dy) > Math.abs(swipe.dx);
  if (isUpSwipe) {
    commitSwipe("up");
  } else if (swipe.dx > THRESHOLD_X) {
    commitSwipe("right");
  } else if (swipe.dx < -THRESHOLD_X) {
    commitSwipe("left");
  } else {
    el.style.transition = "transform 0.3s ease";
    el.style.transform = "";
    resetStamps(el);
  }
}

function commitSwipe(direction) {
  const el = swipe.el;
  const item = State.ingredients[State.index];
  if (!item) return;

  const preference = direction === "right" ? "liked"
                   : direction === "left" ? "disliked"
                   : "maybe";

  // Animate out
  const tx = direction === "right" ? 600 : direction === "left" ? -600 : 0;
  const ty = direction === "up" ? -600 : 0;
  el.style.transition = "transform 0.3s ease, opacity 0.3s ease";
  el.style.transform = `translateX(${tx}px) translateY(${ty}px) rotate(${tx * 0.05}deg)`;
  el.style.opacity = "0";

  // Save to server
  fetch("/api/swipe", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      ingredient: item.name,
      category: item.category,
      preference: preference,
    }),
  });

  State.index++;
  State.swiped++;
  updateProgress();

  setTimeout(() => renderCardStack(), 300);
}

function resetStamps(el) {
  el.querySelectorAll(".swipe-stamp").forEach(s => s.style.opacity = 0);
}

// ===== Keyboard =====
function setupKeyboard() {
  document.addEventListener("keydown", (e) => {
    if (e.key === "ArrowRight") commitSwipeByKey("right");
    else if (e.key === "ArrowLeft") commitSwipeByKey("left");
    else if (e.key === "ArrowUp") commitSwipeByKey("up");
  });
}

function commitSwipeByKey(direction) {
  const stack = document.getElementById("card-stack");
  const topCard = stack?.querySelector('[data-depth="0"]');
  if (!topCard) return;
  swipe.el = topCard;
  commitSwipe(direction);
}

// ===== Button handlers =====
function swipeBtn(direction) {
  commitSwipeByKey(direction);
}
