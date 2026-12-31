import { act, get, post, say, show } from "../app.js";
import { browse, button, h, pickStyle, source, style } from "../parts.js";

const KINDS = [["sfx", "Âm thanh"], ["images", "Hình"], ["fonts", "Kiểu chữ"]];
const HEAVY = [["", "Tiếng thường"], ["thud", "Thụp trầm"], ["kick", "Trống"], ["bass", "Bass ngắn"]];
const state = {};
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const seen = new IntersectionObserver((clips) => clips.forEach(({ target, isIntersecting }) => isIntersecting ? target.play().catch(() => {}) : target.pause()));

function clip(src) {  // from second 1: most effects are at work there
  const video = h("video", { src: `${src}#t=1`, controls: true, muted: true, loop: true, preload: "metadata", playsInline: true });
  if (!still) seen.observe(video);
  return video;
}

function sample(item, kind) {
  const src = `/file?path=${encodeURIComponent(item.file)}`;
  if (!item.file) return "";
  if (kind === "sfx") return h("audio", { controls: true, preload: "none", src });
  if (kind === "images") return h("img", { src, alt: "", loading: "lazy" });
  if (kind === "effects") return clip(src);
  const text = h("p", { className: "letters" }, "Sẹo mờ dần sau 6 tháng"), font = new FontFace(`mau-${item.id}`, `url("${src}")`);
  font.load().then(() => { document.fonts.add(font); text.style.fontFamily = font.family; }, () => text.replaceChildren("Không mở được kiểu chữ này."));
  return text;
}

const row = (kind) => (item) => h("section", { className: `card${item.hidden ? " off" : ""}`, "data-id": item.id },
  h("div", { className: "head" }, h("h3", {}, item.title), item.always ? h("small", {}, "Luôn có") : kind !== "fonts" && button(item.hidden ? "Hiện" : "Ẩn", () =>
    act(() => post("library/hide", { style: style(), kind, id: item.id, hidden: !item.hidden }), item.hidden ? "Đã hiện lại." : "Đã ẩn. Trợ lý sẽ không dùng nữa.").then((ok) => ok && show()))),
  h("p", {}, item.use), sample(item, kind), item.rule && h("a", { href: `#rules/${item.id}` }, "Xem quy tắc"),
  h("small", {}, [item.author, item.license].filter(Boolean).join(" · "), item.source_url && " · ", item.source_url && source(item.source_url, "nguồn")));

const read = (file) => new Promise((done, fail) => {
  const reader = new FileReader();
  reader.onload = () => done(reader.result.split(",")[1] ?? "");
  reader.onerror = () => fail(new Error("Không đọc được file này. Chọn lại file."));
  reader.readAsDataURL(file);
});

function add() {
  const file = h("input", { type: "file", required: true, accept: "audio/*,image/*", onchange: () => {
    const [picked] = file.files;
    name.value = picked?.name.replace(/\.\w+$/, "") ?? "";
    heavy.parentElement.hidden = !picked?.type.startsWith("audio/");
  } });
  const name = h("input", { required: true, maxLength: 60 }), use = h("input", { required: true, placeholder: "Ví dụ: khi chữ nhấn hiện ra" }), author = h("input", { required: true });
  const heavy = h("select", {}, HEAVY.map(([value, text]) => h("option", { value }, text)));
  const license = h("input", { placeholder: "Ví dụ: Pixabay Content License" }), address = h("input", { type: "url", placeholder: "https://…" });
  const elsewhere = h("div", { hidden: true }, h("label", {}, "Giấy phép ", license), h("label", {}, "Địa chỉ trang đã tải ", address));
  const whose = (value, text, checked) => h("label", { className: "inline" }, h("input", { type: "radio", name: "whose", value, checked, onchange: () => {
    elsewhere.hidden = value === "own";
    license.required = address.required = value !== "own";
  } }), text);
  const send = async (event) => {
    event.preventDefault();
    const [picked] = file.files, own = elsewhere.hidden, kind = picked.type.startsWith("audio/") ? "sfx" : "images";
    if (picked.size > 20 * 1024 * 1024) return say("File nặng quá 20 MB. Chọn file nhẹ hơn.", true);
    const ok = await act(async () => post("library/add", { kind, name: name.value, data: await read(picked), meta: { use: use.value, author: author.value,
      license: own ? "tự làm" : license.value, source_url: own ? "" : address.value, kind: kind === "sfx" ? heavy.value : "" } }).then(() => "Đã lưu vào thư viện."));
    if (ok) {
      Object.assign(state, { group: Object.fromEntries(KINDS)[kind], query: "" });
      show();
    }
  };
  return h("details", { className: "add" }, h("summary", {}, "Thêm vào thư viện"),
    h("form", { onsubmit: send }, h("label", {}, "Chọn file âm thanh hoặc hình ", file), h("label", {}, "Tên trong thư viện ", name), h("label", { hidden: true }, "Loại tiếng ", heavy),
      h("label", {}, "Dùng khi nào ", use), h("label", {}, "Ai làm ", author), h("div", {}, whose("own", "Tôi tự làm", true), whose("web", "Tải từ nơi khác", false)), elsewhere,
      h("button", { className: "main" }, "Thêm")));
}

export async function draw(goal, fresh) {
  const found = await get("library", { style: style() });
  const groups = KINDS.map(([kind, name]) => ({ name, items: found.items[kind].map((item) => ({ ...item, kind })) }));
  const effects = Map.groupBy(found.items.effects, (item) => item.group);
  groups.splice(2, 0, ...[...effects].map(([name, items]) => ({ name, items: items.map((item) => ({ ...item, kind: "effects" })) })));
  const home = fresh && goal && groups.find((group) => group.items.some((item) => item.id === goal));
  if (home) Object.assign(state, { group: home.name, query: "" });
  const list = browse(groups, state, (item) => row(item.kind)(item), (item) => `${item.title} ${item.use} ${item.author} ${item.code ?? ""}`);
  if (home) Object.assign(list.querySelector(`[data-id="${goal}"]`), { tabIndex: -1 }).dataset.goal = "";
  return [h("h1", { tabIndex: -1 }, "Thư viện"), pickStyle(found.styles), h("p", { className: "lead" }, effects.size
    ? "Trợ lý chỉ lấy tiếng, hình và hiệu ứng đang hiện ở đây. Hiệu ứng bật tắt theo loại video đang chọn."
    : "Trợ lý chỉ lấy tiếng và hình đang hiện ở đây. Hiệu ứng của video giải thích bật tắt ở Cấu hình."), add(), list];
}
