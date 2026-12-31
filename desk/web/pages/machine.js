import { act, get, post, show } from "../app.js";
import { h } from "../parts.js";

export async function draw() {
  const now = await get("machine"), { ram_gb, free_gb, vram_gb, gpu } = now.measured;
  const user = h("input", { value: now.user, maxLength: 60, autocomplete: "name" }), place = h("input", { value: now.backup_dir, placeholder: "Ví dụ: G:\\Video của tôi" });
  const level = h("select", {}, h("option", { value: "" }, `Giữ như hiện tại (${now.level || "đang tự chỉnh"})`),
    now.levels.map((name) => h("option", { value: name }, name === now.fits ? `${name}, hợp với máy này` : name)));
  return [h("h1", { tabIndex: -1 }, "Máy này"),
    h("form", { onsubmit: async (event) => { event.preventDefault(); if (await act(() => post("machine", { user: user.value, backup_dir: place.value, level: level.value }))) show(); } },
      h("label", {}, "Tên của bạn ", user, h("small", {}, "Ghi vào nhật ký mỗi lần xuất bản cuối.")),
      h("label", {}, "Mức máy ", level, h("small", {}, "Nhẹ thì dựng chậm hơn nhưng máy đỡ nóng, vẫn làm việc khác được.")),
      h("label", {}, "Thư mục sao lưu ", place, h("small", {}, "Bản cuối được chép vào đây khi bạn bấm Sao lưu.")),
      h("button", { className: "main" }, "Lưu")),
    h("p", { className: "lead" }, `Máy có ${Math.round(ram_gb)} GB bộ nhớ, ${gpu ? `card ${gpu} ${Math.round(vram_gb)} GB, ` : "không có card đồ hoạ rời, "}ổ đĩa còn ${Math.round(free_gb)} GB.`),
    now.refuse && h("p", { className: "problems" }, now.refuse)];
}
