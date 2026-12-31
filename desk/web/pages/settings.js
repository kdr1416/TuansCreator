import { act, get, post, show } from "../app.js";
import { browse, button, h, style, turnTo } from "../parts.js";

const BY = { machine: ["Máy làm", "Máy tự áp dụng khi dựng video"], check: ["Máy kiểm", "Máy soi và báo khi video lệch mức này"],
  assistant: ["Trợ lý theo", "Trợ lý được dặn làm theo số này"] };
const LEVELS = [["off", "Tắt"], ["warn", "Nhắc"], ["block", "Chặn"]];
const state = {};
let now = {}, sha = "", shared = false;

/** What is being tuned: the numbers every kind shares, or one kind of video. */
const target = () => shared ? "shared" : style();

const shown = (value) => value === null || value === undefined ? "" : String(value).replace(".", ",");
const number = (text) => /^\s*-?\d+([.,]\d+)?\s*$/.test(text) ? Number(text.replace(",", ".")) : text;

/** A text box that saves when left, or on Enter. */
function box(value, label, save, tag = "input") {
  const made = h(tag, { value, ariaLabel: label, oninput: () => made.setAttribute("data-busy", ""), onchange: () => { made.removeAttribute("data-busy"); save(made.value); } });
  return made;
}

/** The slider saves once it rests, not at every step. */
function slider(item, text, save) {
  let wait = 0;
  const rest = () => { clearTimeout(wait); wait = 0; made.removeAttribute("data-busy"); save(made.valueAsNumber); };
  const made = h("input", { type: "range", ariaLabel: `${item.title}, thanh kéo`, min: item.min, max: item.max, step: item.step ?? 1,
    oninput: () => { made.setAttribute("data-busy", ""); text.value = shown(made.valueAsNumber); },
    onchange: () => { clearTimeout(wait); wait = setTimeout(rest, 400); }, onblur: () => wait && rest() });
  made.value = item.value;
  return made;
}

const pick = (label, options, value, save) => h("select", { ariaLabel: label, onchange: (event) => save(options[event.target.value][0]) },
  options.map(([one, name], n) => h("option", { value: n, selected: one === value }, name)));

const CONTROLS = {
  number(item, save) {
    const text = box(shown(item.value), item.title, (typed) => save(number(typed)));
    return [slider(item, text, save), text, item.unit];
  },
  range(item, save) {
    const ends = item.value.map((value, n) => box(shown(value), `${item.title}, ${n ? "đến" : "từ"}`, () => save(ends.map((end) => number(end.value)))));
    return ["từ", ends[0], "đến", ends[1], item.unit];
  },
  choice: (item, save) => [pick(item.title, item.options, item.value, save)],
  switch: (item, save) => [h("input", { type: "checkbox", role: "switch", ariaLabel: item.title, checked: item.value, onchange: (event) => save(event.target.checked) })],
  color: (item, save) => [h("input", { type: "color", ariaLabel: `${item.title}, bảng màu`, value: item.value, onchange: (event) => save(event.target.value.toUpperCase()) }),
    box(item.value, item.title, (typed) => save(typed.trim()))],
  list(item, save) {
    if (!item.options) return [box(item.value.join(", "), item.title, (typed) => save(typed.split(/[,\n]/).map((word) => word.trim()).filter(Boolean)), "textarea")];
    const boxes = item.options.map(([value, name]) => h("input", { type: "checkbox", value, checked: item.value.includes(value), disabled: item.always?.includes(value),
      ariaLabel: name, onchange: () => save(boxes.filter((one) => one.checked).map((one) => one.value)) }));
    return boxes.map((one, n) => h("label", {}, one, item.options[n][1]));
  },
  map: (item, save) => [box(Object.entries(item.value).map((pair) => pair.join(" = ")).join("\n"), item.title, (typed) =>
    save(Object.fromEntries(typed.split("\n").filter((line) => line.trim()).map((line) => {
      const [from, ...to] = line.split("=");
      return [from.trim(), to.join("=").trim()];
    }))), "textarea"), h("small", {}, "Mỗi dòng một cặp: chữ cũ = chữ mới")],
  level: () => [],
};

function row(item) {
  // the new values are read before the next change in line goes out, or the server would call that one out of date
  const send = (path, body, kind = target()) => act(async () => {
    try {
      await post(path, { style: kind, ...body() });
    } finally {
      await refresh(item.id);
    }
  });
  const change = (what) => send("settings", () => ({ sha, changes: { [item.id]: what } }));
  const [by, why] = BY[item.by], { own, label, back, kept } = item.from;
  return h("section", { className: "row", "data-id": item.id },
    h("div", { className: "about" }, h("h3", {}, item.title), h("p", {}, item.help), h("small", { title: why }, by), item.changed && h("small", { className: "changed" }, "Đã sửa"),
      label && h("small", { className: own ? "own" : "" }, `${own ? "●" : "○"} ${label}`), kept.length > 0 && h("small", {}, `Giữ số riêng: ${kept.join(", ")}`)),
    h("div", { className: "set" }, CONTROLS[item.kind](item, (value) => change({ value })),
      item.level && pick(`${item.title}, mức`, LEVELS, item.level, (level) => change({ level })),
      back && button(`↺ ${back}`, () => send("settings/lower", () => ({ sha, ids: [item.id] }))),
      item.changed && button("Về lại bản mẫu", () => send("reset", () => ({ what: "setting", id: item.id })))));
}

const FIELDS = "input, select, textarea, button";

/** After a save: only rows that changed are drawn again, so nobody loses the box they are typing in. */
async function refresh(saved) {
  const before = now, groups = await load();
  for (const item of groups.flatMap((group) => group.items)) {
    const old = document.querySelector(`main [data-id="${CSS.escape(item.id)}"]`);
    if (!old || old.querySelector("[data-busy]") || (item.id !== saved && JSON.stringify(item) === JSON.stringify(before[item.id]))) continue;
    const at = [...old.querySelectorAll(FIELDS)].indexOf(document.activeElement), fresh = row(item);
    old.replaceWith(fresh);
    if (at >= 0) (fresh.querySelectorAll(FIELDS)[at] ?? fresh.querySelector(FIELDS)).focus();
  }
}

let kept = [];

async function load() {
  const found = await get("settings", { style: target() });
  sha = found.sha;
  now = Object.fromEntries(found.groups.flatMap((group) => group.items).map((item) => [item.id, item]));
  kept.splice(0, Infinity, ...found.groups);
  kept.styles = found.styles;
  return kept;
}

let picked = false;

function pickKind(styles) {
  const turn = (id) => turnTo(() => {
    shared = id === "shared";
    picked = true;
    if (!shared) localStorage.setItem("style", id);
  }, show);
  const boxes = [{ id: "shared", name: "Bản chung" }, ...styles].map(({ id, name }) => {
    const one = h("input", { type: "radio", name: "kind", value: id, checked: id === target(), onchange: () => turn(id) });
    if (picked && one.checked) one.setAttribute("data-goal", "");  // the arrow keys go on from here
    return h("label", {}, one, name);
  });
  picked = false;
  return h("fieldset", { className: "kinds" }, h("legend", {}, "Đang chỉnh:"), boxes);
}

export async function draw(goal, fresh) {
  if (fresh) shared = false;
  let groups;
  try {
    groups = await load();
  } catch (error) {  // a broken file stops its own kind, not the way to the others
    const { styles } = await get("settings", { style: "shared" }).catch(() => { throw error; });
    return [h("h1", { tabIndex: -1 }, "Cấu hình"), pickKind(styles), h("p", { className: "problems" }, error.message)];
  }
  if (goal) Object.assign(state, { query: "", group: groups.find((group) => group.items.some((item) => item.id === goal))?.name });
  const list = browse(groups, state, row, (item) => `${item.title} ${item.help} ${item.id}`);
  if (goal) list.querySelector(`[data-id="${CSS.escape(goal)}"]`)?.querySelector("input:not([type=range]), select, textarea")?.setAttribute("data-goal", "");
  const kind = groups.styles.find(({ id }) => id === style());
  return [h("h1", { tabIndex: -1 }, "Cấu hình"), pickKind(groups.styles),
    h("p", { className: "lead" }, shared ? "Đổi ở đây là đổi cho mọi loại video chưa có số riêng. "
      : `${kind?.about ?? ""} Đổi ở đây chỉ đổi cho “${kind?.name}”. Mục ghi “Theo …” đang dùng số của nơi đó. `,
      h("a", { href: "#onboard" }, "Chọn lại gu qua 8 câu hỏi")), list];
}
