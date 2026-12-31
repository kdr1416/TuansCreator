import { act, get, post, show } from "../app.js";
import { button, h, pickStyle, style } from "../parts.js";

// not location.hash: a change of address clears the message
const leave = () => { history.pushState(null, "", "#videos"); show(); };

const choice = (id, side, { name, file }) => h("label", {},
  file && h("video", { src: `/file?path=${encodeURIComponent(file)}`, controls: true, loop: true, preload: "metadata", playsInline: true, ariaLabel: `Đoạn mẫu: ${name}` }),
  h("span", {}, h("input", { type: "radio", name: id, value: side }), name));

export async function draw() {
  let found = await get("taste", { style: style() });
  if (!found.styles.some(({ id }) => id === style())) {  // the questions are about real footage
    localStorage.setItem("style", found.styles[0].id);
    found = await get("taste", { style: style() });
  }
  const send = async (event) => {
    event.preventDefault();
    const picks = Object.fromEntries(new FormData(event.target));
    if (await act(() => post("taste", { style: style(), sha: found.sha, picks }))) leave();
  };
  return [h("h1", { tabIndex: -1 }, "Chọn gu của bạn"),
    h("p", { className: "lead" }, "Xem hai đoạn mẫu rồi chọn đoạn bạn thích. Câu nào không chọn thì giữ như hiện tại. Mọi thứ đổi lại được ở mục Cấu hình."),
    pickStyle(found.styles),
    h("form", { className: "taste", onsubmit: send },
      found.pairs.map((pair) => h("fieldset", {}, h("legend", {}, pair.question), h("div", {}, choice(pair.id, "a", pair.a), choice(pair.id, "b", pair.b)))),
      h("div", { className: "buttons" }, h("button", { className: "main" }, "Lưu lựa chọn"),
        button("Bỏ qua", async () => { if (await act(() => post("taste/skip"), "Đã bỏ qua. Làm lại lúc nào cũng được ở mục Cấu hình.")) leave(); })))];
}
