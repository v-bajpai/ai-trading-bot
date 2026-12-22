const $ = (id) => document.getElementById(id);
const el = (tag, text, name) => { const e = document.createElement(tag); if (text != null) e.textContent = text; if (name) e.className = name; return e; };
const svg = (tag, attrs, text) => { const e = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text != null) e.textContent = text; return e; };
const sign = (x) => (Math.abs(x) < 0.005 ? "0.00" : (x > 0 ? "+" : "") + x.toFixed(2));
const usd = (x) => "$" + x.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;

/* Words tinted by how much they moved the score */
function words(list) {
  const line = el("span");
  list.forEach(([word, change], i) => {
    if (i) line.append(" ");
    if (Math.abs(change) < 0.06) return line.append(word);
    const m = el("mark", word), strength = Math.min(0.75, 0.18 + Math.abs(change) * 0.7);
    m.style.background = change > 0 ? `rgba(18,168,116,${strength})` : `rgba(232,98,74,${strength})`;
    m.title = `${sign(change)} to the score`;
    line.append(m);
  });
  return line;
}

function gauge(root) {
  const at = (x, r) => { const a = Math.PI * (1 - (x + 1) / 2); return [120 + r * Math.cos(a), 122 - r * Math.sin(a)]; };
  const arc = (from, to, colour) => svg("path", { d: `M${at(from, 98)}A98 98 0 0 1 ${at(to, 98)}`, fill: "none", stroke: colour, "stroke-width": 12 });
  root.append(arc(-1, -0.31, "#e8624a"), arc(-0.29, 0.29, "#40534b"), arc(0.31, 1, "#12a874"));
  for (const [x, text, anchor] of [[-0.3, "Sell", "end"], [0.3, "Buy", "start"]]) {
    const [px, py] = at(x, 111);
    root.append(svg("text", { x: px, y: py, "text-anchor": anchor }, text));
  }
  const needle = svg("g", { class: "needle" });
  needle.append(svg("path", { d: "M116 122L120 38L124 122Z", fill: "#eef6f2" }), svg("circle", { cx: 120, cy: 122, r: 7, fill: "#eef6f2" }));
  root.append(needle);
  return (x) => { needle.style.transform = `rotate(${x * 90}deg)`; };
}

/* The replayed week */
const setMood = gauge($("gauge"));
let data, step = 0, chosen = 0, picked = false, timer = null, fast = false;
const clock = (s) => { const m = 570 + (s % data.steps_per_day) * 30; return `Day ${Math.floor(s / data.steps_per_day) + 1}, ${((Math.floor(m / 60) + 11) % 12) + 1}:${String(m % 60).padStart(2, "0")}`; };
const recent = (c) => c.headlines.filter((h) => h.step <= step && h.step > step - data.window);
const mood = (c) => { const r = recent(c); return r.length ? r.reduce((a, h) => a + h.score, 0) / r.length : 0; };

function chart(hover) {
  const root = $("chart"), W = root.clientWidth || 700, H = root.clientHeight || 290, c = data.companies[chosen];
  const last = data.value.length - 1, low = Math.min(...c.prices), high = Math.max(...c.prices), pad = (high - low) * 0.14;
  const x = (s) => 6 + (s / last) * (W - 66), y = (p) => 10 + ((high + pad - p) / (high - low + 2 * pad)) * (H - 40);
  root.setAttribute("viewBox", `0 0 ${W} ${H}`); root.replaceChildren();
  for (let i = 0; i <= 3; i++) {
    const p = low + ((high - low) * i) / 3;
    root.append(svg("line", { class: "grid", x1: 0, x2: W - 56, y1: y(p), y2: y(p) }), svg("text", { x: W, y: y(p) + 4, "text-anchor": "end" }, p.toFixed(2)));
  }
  for (let d = 0; d * data.steps_per_day < last; d++) root.append(svg("text", { x: x(d * data.steps_per_day), y: H - 5 }, `Day ${d + 1}`));
  const trades = data.events.filter((e) => e.company === c.name && e.action !== "hold" && e.step <= step);
  trades.forEach((e, i) => {
    if (e.action !== "buy") return;
    const end = trades[i + 1]?.step ?? step;
    root.append(svg("rect", { class: "held", x: x(e.step), y: 0, width: Math.max(0, x(end) - x(e.step)), height: H - 26 }));
  });
  root.append(svg("polyline", { class: "line", points: c.prices.slice(0, step + 1).map((p, s) => `${x(s)},${y(p)}`).join(" ") }));
  root.append(svg("circle", { cx: x(step), cy: y(c.prices[step]), r: 4.5, fill: "#70d3ea", class: "mark" }));
  for (const e of trades) {
    const px = x(e.step), py = y(e.price);
    root.append(svg("path", { class: `mark ${e.action}`, d: e.action === "buy" ? `M${px} ${py + 5}l9 16h-18z` : `M${px} ${py - 5}l9 -16h-18z` }));
  }
  const tip = $("tip");
  tip.hidden = hover == null;
  if (hover == null) return;
  const s = Math.max(0, Math.min(step, Math.round(((hover - 6) / (W - 66)) * last)));
  root.append(svg("line", { class: "cross", x1: x(s), x2: x(s), y1: 0, y2: H - 26 }), svg("circle", { cx: x(s), cy: y(c.prices[s]), r: 4, fill: "#eef6f2" }));
  tip.textContent = `${clock(s)}  ${usd(c.prices[s])}`;
  tip.style.left = `${Math.min(x(s) + 32, W - tip.offsetWidth)}px`;
}

function render(moved) {
  const news = data.companies.findIndex((c) => c.headlines.some((h) => h.step === step));
  if (moved && news >= 0 && !picked) chosen = news;
  const c = data.companies[chosen];
  $("clock").textContent = clock(step); $("time").value = step; $("time").setAttribute("aria-valuetext", clock(step));
  $("account").textContent = usd(data.value[step]);
  [...$("tabs").children].forEach((b, i) => { b.setAttribute("aria-pressed", i === chosen); b.lastChild.textContent = usd(data.companies[i].prices[step]); });
  const m = mood(c); setMood(m); $("mood").textContent = sign(m);
  const latest = data.events.filter((e) => e.company === c.name && e.step <= step).at(-1);
  $("decision").textContent = latest ? `${latest.action[0].toUpperCase() + latest.action.slice(1)}: ${latest.reason}` : "Waiting for news";
  $("stream").replaceChildren(...data.companies.flatMap((k) => k.headlines).filter((h) => h.step <= step).sort((a, b) => b.step - a.step).map((h) => {
    const li = el("li", null, moved && h.step === step ? "new" : ""); li.append(words(h.words), el("b", sign(h.score)), el("small", clock(h.step))); return li;
  }));
  const orders = data.events.filter((e) => e.action !== "hold" && e.step <= step).reverse();
  $("orders").replaceChildren(...(orders.length ? orders.map((e) => {
    const li = el("li", null, moved && e.step === step ? "new" : "");
    li.append(el("span", `${e.action === "buy" ? "Bought" : "Sold"} ${e.shares} ${e.company}`), el("b", usd(e.price)), el("small", `${clock(e.step)}, ${e.reason}`)); return li;
  }) : [el("li", "None yet")]));
  if (step === data.value.length - 1) {
    const change = data.value[step] - data.cash;
    $("orders").prepend(el("li", `Week over. The bot ${change < 0 ? "lost" : "made"} ${usd(Math.abs(change))}. With random prices, that's luck.`));
  }
  chart();
  return news >= 0;
}
function pause() { clearTimeout(timer); timer = null; $("play").textContent = step >= data.value.length - 1 ? "Replay" : "Play"; }
function tick() {
  step++;
  const news = render(true);
  if (step >= data.value.length - 1) return pause();
  timer = setTimeout(tick, (news ? 1900 : 260) / (fast ? 3 : 1));
}
function play() { if (step >= data.value.length - 1) { step = 0; render(); } $("play").textContent = "Pause"; clearTimeout(timer); timer = setTimeout(tick, 200); }

fetch("simulation.json").then((r) => { if (!r.ok) throw new Error("missing"); return r.json(); }).then((d) => {
  data = d; $("time").max = d.value.length - 1;
  d.companies.forEach((c, i) => { const b = el("button"); b.type = "button"; b.append(el("span", c.name), el("span")); b.onclick = () => { chosen = i; picked = true; render(); }; $("tabs").append(b); });
  $("play").onclick = () => (timer ? pause() : play());
  $("fast").onclick = () => { fast = !fast; $("fast").setAttribute("aria-pressed", fast); $("fast").textContent = fast ? "1x speed" : "3x speed"; };
  $("time").oninput = (e) => { step = Number(e.target.value); pause(); render(); };
  $("chart").onpointermove = (e) => chart(e.clientX - $("chart").getBoundingClientRect().left);
  $("chart").onpointerleave = () => chart();
  addEventListener("resize", () => chart());
  if (still) { step = d.value.length - 1; render(); return pause(); }
  render();
  let started = false;
  new IntersectionObserver(([entry]) => {
    if (entry.isIntersecting && !started) { started = true; if (!timer && step === 0) play(); }
    else if (!entry.isIntersecting && timer) { pause(); }
  }, { threshold: 0.15 }).observe(document.querySelector(".dash"));
}).catch(() => { $("note").textContent = "The replay didn't load. Refresh the page to try again."; });

/* Light up the steps in the hero, one after another */
const steps = [...document.querySelectorAll(".steps li")];
let lit = 0;
steps[0].classList.add("on");
if (!still) setInterval(() => { steps[lit].classList.remove("on"); lit = (lit + 1) % steps.length; steps[lit].classList.add("on"); }, 1100);

/* FinBERT in the browser */
const LIBRARY = "https://cdn.jsdelivr.net/npm/@huggingface/transformers@4.3.2";
const REVISION = "8f269abebfdd9009d7d9b5e96af7e5c6bfe50b20";
const setScore = gauge($("gauge2"));
let model = null;
for (const text of ["Airline cancels flights after pilots walk out", "Toy maker posts record holiday sales", "Bank says losses were smaller than feared"]) {
  const b = el("button", text); b.type = "button"; b.onclick = () => { $("text").value = text; if (model) $("form").requestSubmit(); }; $("chips").append(b);
}
async function load() {
  const { pipeline } = await import(LIBRARY);
  return pipeline("text-classification", "Xenova/finbert", {
    dtype: "q8", revision: REVISION,
    progress_callback: (p) => {
      if (p.status !== "progress" || !p.file.endsWith(".onnx")) return;
      $("progress").value = p.progress; $("status").textContent = `Downloading FinBERT: ${Math.round(p.progress)}%`;
    },
  });
}
async function scores(texts) {
  const out = await model(texts, { top_k: null });
  return out.map((labels) => { const get = (n) => labels.find((l) => l.label === n).score; return get("positive") - get("negative"); });
}
$("form").onsubmit = async (event) => {
  event.preventDefault();
  if ($("go").disabled) return;
  const list = $("text").value.trim().split(/\s+/).filter(Boolean);
  if (!list.length) { $("status").textContent = "Type a headline first."; return; }
  $("go").disabled = true;
  try {
    if (!model) { $("progress").hidden = false; $("status").textContent = "Getting ready"; model = await load(); }
    $("progress").hidden = true; $("status").textContent = "Reading";
    const [full] = await scores([list.join(" ")]);
    setScore(full); $("score").textContent = sign(full);
    // Take out each word in turn to see which ones mattered.
    const changes = [];
    if (list.length > 1) for (let i = 0; i < list.length; i++) changes.push(full - (await scores([list.toSpliced(i, 1).join(" ")]))[0]);
    $("words").replaceChildren(words(list.map((w, i) => [w, changes[i] ?? 0])));
    $("status").textContent = full >= 0.3 ? "Good news. The bot would want two more like it before buying." : full <= -0.3 ? "Bad news. Enough of these and the bot would sell." : "Not strong enough either way.";
    $("go").textContent = "Score it";
  } catch (error) {
    console.warn(error);
    $("progress").hidden = true;
    $("status").textContent = model ? "That headline couldn't be scored. Try another." : "FinBERT couldn't load. Check your connection and try again.";
  }
  $("go").disabled = false;
};
