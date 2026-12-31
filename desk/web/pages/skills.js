import { act, get, post, show } from "../app.js";
import { button, h, writing } from "../parts.js";

const open = new Set();

export async function draw() {
  const save = (path, body, done) => act(async () => { await post(path, body); }, done).then((ok) => ok && show());
  return [h("h1", { tabIndex: -1 }, "Skill"),
    h("p", { className: "lead" }, "Mỗi skill là bản hướng dẫn trợ lý làm một khâu. Thường không cần sửa. Phiên trợ lý mở sau khi lưu sẽ dùng bản mới."),
    ...(await get("skills")).map((skill) => {
      const box = writing(skill.body, `Nội dung skill ${skill.title}`);
      return h("details", { open: open.has(skill.id), "data-id": skill.id, ontoggle: (event) => open[event.target.open ? "add" : "delete"](skill.id) },
        h("summary", {}, skill.title, skill.changed && h("small", { className: "changed" }, "Đã sửa")), skill.about && h("p", {}, skill.about), box,
        h("div", { className: "buttons" }, button("Lưu", () => save("skill", { id: skill.id, body: box.value, sha: skill.sha }), { className: "main" }),
          skill.changed && button("Về lại bản mẫu", () => save("reset", { what: "skill", id: skill.id }, "Đã về bản mẫu."))));
    })];
}
