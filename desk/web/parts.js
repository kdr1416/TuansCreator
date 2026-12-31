// Pieces the sections share. Text from people and files goes in as text, never as HTML.
import { leaving, settled, show } from "./app.js";

export function h(tag, props = {}, ...inside) {
  const made = document.createElement(tag);
  for (const [name, value] of Object.entries(props)) {
    if (name in made && name !== "list") made[name] = value;
    else if (value !== undefined) made.setAttribute(name, value);
  }
  made.append(...inside.flat().filter((part) => part || part === 0));
  return made;
}

export const button = (text, onclick, props = {}) => h("button", { type: "button", onclick, ...props }, text);

/** A web address, and nothing else, becomes a link. */
export const source = (address, text) =>
  /^https?:\/\//.test(address) ? h("a", { href: address, target: "_blank", rel: "noopener noreferrer" }, text || address) : text || address;

export const style = () => localStorage.getItem("style") ?? "footage-edit-punchy";

/** Another kind of video, once what was typed is saved; `back` when the person stays with unsaved text. */
export async function turnTo(set, back) {
  await settled();
  if (!leaving()) return back();
  set();
  show();
}

export const pickStyle = (styles) => h("div", { className: "pick" }, h("label", {}, "Loại video ",
  h("select", { onchange: ({ target }) => turnTo(() => localStorage.setItem("style", target.value), () => { target.value = style(); }) },
    styles.map(({ id, name }) => h("option", { value: id, selected: id === style() }, name)))),
  h("small", {}, styles.find(({ id }) => id === style())?.about));

/** A box for longer text that says when it holds something unsaved. */
export function writing(text, label) {
  const box = h("textarea", { value: text, ariaLabel: label, oninput: () => box.toggleAttribute("data-dirty", box.value !== text) });
  box.rows = Math.min(24, text.split("\n").reduce((rows, line) => rows + 1 + Math.floor(line.length / 80), 1));
  return box;
}

const plain = (text) => text.normalize("NFD").replace(/\p{M}/gu, "").replace(/đ/gi, "d").toLowerCase();

/** Groups on the left, one of them on the right; a search looks through all of them. `state` {group, query} outlives a redraw. */
export function browse(groups, state, row, words) {
  const side = h("div", { className: "groups", role: "group", ariaLabel: "Nhóm" }), list = h("div", { className: "list" });
  if (!groups.some((group) => group.name === state.group)) state.group = groups[0]?.name;
  const search = h("input", { type: "search", placeholder: "Tìm…", ariaLabel: "Tìm", value: state.query ?? "", oninput: () => { state.query = search.value; fill(); } });

  function fill() {
    const asked = plain(state.query ?? "").split(/\s+/).filter(Boolean);
    const found = asked.length
      ? groups.map((group) => ({ ...group, items: group.items.filter((item) => asked.every((word) => plain(`${group.name} ${words(item)}`).includes(word))) }))
        .filter((group) => group.items.length)
      : groups.filter((group) => group.name === state.group);
    list.replaceChildren(...found.flatMap((group) => [h("h2", {}, group.name), group.note && h("p", { className: "lead" }, group.note), ...group.items.map(row)]).filter(Boolean));
    if (!found.length) list.append(h("p", {}, "Không thấy mục nào. Thử từ khác."));
    for (const one of side.children) one.ariaPressed = String(!asked.length && one.textContent === state.group);
  }
  side.append(...groups.map((group) => button(group.name, () => {
    Object.assign(state, { group: group.name, query: "" });
    search.value = "";
    fill();
  })));
  fill();
  return h("div", { className: "browse" }, h("div", { className: "side" }, search, side), list);
}
