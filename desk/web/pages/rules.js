import { act, get, post, show } from "../app.js";
import { browse, button, h, pickStyle, style, writing } from "../parts.js";

const LOCKS = ["Thông tin y khoa phải có nguồn", "Không lộ thông tin bệnh nhân", "Không nháy sáng tới mức gây hại"];
const MARKS = /\{([\w.-]+)\}|\[([^\]]+)\]\([^)]*\)|\*\*(.+?)\*\*|`([^`]+)`/g;
const state = {};
let links = {}, effects = {};

/** One line of a rule: numbers lead to their setting, names of effects to their sample, the rest of the marks become plain formatting. */
function inline(text, numbers) {
  const parts = [];
  let from = 0;
  for (const found of text.matchAll(MARKS)) {
    const [whole, number, link, bold, code] = found;
    parts.push(text.slice(from, found.index));
    if (number) parts.push(!(number in numbers) ? whole : links[number] ? h("a", { href: `#settings/${links[number]}`, title: "Đổi ở mục Cấu hình" }, numbers[number]) : numbers[number]);
    else if (code in effects) parts.push(h("a", { href: `#library/${effects[code].id}`, title: "Xem mẫu" }, h("code", {}, code)));
    else if (code) parts.push(h("code", {}, ...inline(code, numbers)));
    else parts.push(bold ? h("strong", {}, ...inline(bold, numbers)) : h("span", {}, ...inline(link, numbers)));
    from = found.index + whole.length;
  }
  return [...parts, text.slice(from)].filter(Boolean);
}

function rich(item) {
  const out = [];
  for (const line of item.body.split("\n")) {
    const last = out.at(-1);
    if (/^\s*\|/.test(line)) {
      if (/^[\s|:-]+$/.test(line)) continue;
      const cells = line.trim().replace(/^\||\|$/g, "").split(/(?<!\\)\|/);
      const table = last?.tagName === "TABLE" ? last : h("table");
      if (table !== last) out.push(table);
      table.append(h("tr", {}, cells.map((cell) => h(table.rows.length ? "td" : "th", {}, inline(cell.trim(), item.numbers)))));
    } else if (/^\s*[-*] /.test(line)) out.push(h("p", { className: "point" }, inline(line.replace(/^\s*[-*] /, ""), item.numbers)));
    else if (line.trim()) out.push(h(/^#+ /.test(line) ? "h4" : "p", {}, inline(line.replace(/^#+ /, ""), item.numbers)));
  }
  return out;
}

const save = (path, body, done) => act(async () => { await post(path, body); }, done).then((ok) => ok && show());

function row(item) {
  const text = h("div", { className: "text" }, rich(item));
  const edit = button("Sửa", () => {
    const box = writing(item.body, "Lời dặn");
    text.replaceChildren(box,
      Object.keys(item.numbers).length ? h("small", {}, "Chữ trong ngoặc nhọn, như {caption.top}, là con số ở mục Cấu hình. Giữ nguyên thì số tự cập nhật.") : "",
      h("div", { className: "buttons" }, button("Lưu", () => save("text", { id: item.id, body: box.value, sha: item.sha }), { className: "main" }), button("Thôi", () => { text.replaceChildren(...rich(item)); edit.hidden = false; edit.focus(); })));
    edit.hidden = true;
    box.focus();
  });
  return h("section", { className: `rule${item.off ? " off" : ""}`, "data-id": item.id },
    h("div", { className: "head" }, h("h3", {}, item.title), item.changed && h("small", { className: "changed" }, "Đã sửa"),
      item.locked ? h("small", {}, "Luôn bật") : h("label", {}, h("input", { type: "checkbox", role: "switch", checked: !item.off, ariaLabel: `Dùng quy tắc ${item.title}`,
        onchange: (event) => save("text/off", { id: item.id, off: !event.target.checked }, event.target.checked ? "Đã lưu: bật lại quy tắc." : "Đã lưu: tắt quy tắc.").then(show) }), "Đang dùng")),
    text,
    !item.locked && h("div", { className: "buttons" }, !item.off && edit,
      item.own ? button("Xoá", () => save("reset", { what: "rule", id: item.id }, "Đã xoá. Bấm Hoàn tác để lấy lại."))
        : item.changed && button("Về lại bản mẫu", () => save("reset", { what: "rule", id: item.id }, "Đã về bản mẫu."))));
}

function add() {
  const title = h("input", { required: true, maxLength: 80 }), body = writing("", "Lời dặn");
  body.rows = 3;
  return h("details", { className: "add" }, h("summary", {}, "Thêm quy tắc của bạn"),
    h("form", { onsubmit: (event) => { event.preventDefault(); state.group = "Quy tắc riêng"; save("text/add", { title: title.value, body: body.value }); } },
      h("label", {}, "Tên quy tắc ", title), h("label", {}, "Trợ lý phải làm gì", body), h("button", { className: "main" }, "Thêm")));
}

export async function draw(goal, fresh) {
  const found = await get("rules", { style: style() });
  ({ links, effects } = found);
  const groups = found.groups.map((group) => ({ ...group, name: group.name.replace(/^STYLE\.md — | \(footage-edit\)$/g, "").replace(/^./, (first) => first.toUpperCase()) }));
  const rule = fresh && Object.values(effects).find((effect) => effect.id === goal)?.rule;
  const home = rule && groups.find((group) => group.items.some((item) => item.id === rule));
  if (home) Object.assign(state, { group: home.name, query: "" });
  const list = browse(groups, state, row, (item) => `${item.title} ${item.shown}`);
  if (home) {
    const text = list.querySelector(`[data-id="${CSS.escape(rule)}"]`), to = `a[href="#library/${goal}"]`;
    const line = (text.querySelector(`td:first-child ${to}, .point > ${to}:first-child`) ?? text.querySelector(to))?.closest("tr, p, h4") ?? text;
    line.tabIndex = -1;
    line.dataset.goal = "";
  }
  return [h("h1", { tabIndex: -1 }, "Quy tắc"),
    h("section", { className: "locks" }, h("h2", {}, "Ba điều luôn bật"), h("ul", {}, LOCKS.map((lock) => h("li", {}, lock)))),
    pickStyle(found.styles), h("p", { className: "lead" }, "Trợ lý đọc các quy tắc này khi làm video. Con số có gạch chân thì đổi ở mục Cấu hình."), add(), list];
}
