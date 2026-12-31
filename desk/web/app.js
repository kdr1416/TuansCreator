// Which section shows, calls to the server, messages and Hoàn tác. Each section draws itself in pages/.
import * as library from "./pages/library.js";
import * as machine from "./pages/machine.js";
import * as onboard from "./pages/onboard.js";
import * as rules from "./pages/rules.js";
import * as settings from "./pages/settings.js";
import * as skills from "./pages/skills.js";
import * as videos from "./pages/videos.js";

const PAGES = { videos, settings, rules, skills, library, machine, onboard };
const main = document.querySelector("main"), note = document.querySelector("#note"), undo = document.querySelector("#undo");
let turn = 0, line = Promise.resolve();

export function say(text, bad = false) {
  note.textContent = text;
  note.className = bad ? "bad" : "";
}

async function call(path, options) {
  let answer, body;
  try {
    answer = await fetch(path, options);
    body = await answer.json();
  } catch {
    throw new Error("Trang đã tắt nên chưa làm được. Mở lại bằng biểu tượng “Video của tôi” trên màn hình.");
  }
  if (!answer.ok) throw new Error(body.error);
  undo.disabled = !body.undo;
  undo.title = body.undo ?? "Chưa có việc nào để hoàn tác";
  return body.data;
}

export const get = (path, ask = {}) => call(`/api/${path}?${new URLSearchParams(ask)}`);
export const post = (path, body = {}) => call(`/api/${path}`, { method: "POST", body: JSON.stringify(body) });

/** Do one thing after the ones before it. True when it worked; otherwise the reason is on screen. */
export function act(job, done = "Đã lưu.") {
  return line = line.then(async () => {
    say("Đang làm…");
    try {
      const said = await job();
      say(typeof said === "string" ? said : done);
      return true;
    } catch (error) {
      say(error.message, true);
      return false;
    }
  });
}

/** When everything asked for so far is done. */
export const settled = () => line;

/** Draw the section in the address again. */
export async function show() {
  const place = decodeURIComponent(location.hash.slice(1)) || "videos";
  const [name, ...rest] = place.split("/"), mine = ++turn, fresh = main.dataset.shown !== place, top = fresh ? 0 : scrollY;
  const slow = setTimeout(() => note.textContent || say("Đang mở…"), 300);  // "Đã lưu." stays
  let drawn;
  try {
    drawn = await (PAGES[name] ?? videos).draw(rest.join("/"), fresh);  // fresh: just arrived, not drawn again after a change
  } catch (error) {
    if (mine === turn) say(error.message, true);
    return;
  } finally {
    clearTimeout(slow);
  }
  if (mine !== turn) return;
  if (note.textContent === "Đang mở…") say("");
  for (const link of document.querySelectorAll("header a")) {
    if (link.hash === `#${name}`) link.ariaCurrent = "page";
    else link.removeAttribute("aria-current");
  }
  const lost = main.contains(document.activeElement);
  main.replaceChildren(...drawn.filter(Boolean));
  main.dataset.shown = place;
  scrollTo(0, top);
  const goal = main.querySelector("[data-goal]") ?? (lost ? main.querySelector("h1") : null);
  goal?.focus();
  goal?.scrollIntoView({ block: "nearest" });
}

export const leaving = () => !main.querySelector("[data-dirty]") || confirm("Phần đang viết dở chưa lưu. Bỏ phần đó?");

addEventListener("hashchange", () => {
  if (leaving()) {
    say("");
    show();
  } else history.replaceState(null, "", `#${main.dataset.shown}`);
});
addEventListener("beforeunload", (event) => main.querySelector("[data-dirty]") && event.preventDefault());
undo.addEventListener("click", async () => {
  if (leaving() && await act(async () => `Đã hoàn tác: ${await post("undo")}`)) show();
});
// the taste questions open by themselves until they were answered or skipped once
if (!location.hash && !(await get("taste").catch(() => ({ asked: true }))).asked && !location.hash) history.replaceState(null, "", "#onboard");
show();
