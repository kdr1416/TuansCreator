import { act, get, post, show } from "../app.js";
import { button, h, source } from "../parts.js";

const TICKS = [["medical", "Câu y khoa đúng với nguồn"], ["rights", "Hình, nhạc, âm thanh có quyền dùng"], ["consent", "Người trong hình đã đồng ý"],
  ["privacy", "Không lộ tên hay thông tin bệnh nhân, chỗ nhạy cảm đã che"], ["watched", "Tôi đã xem hết video"]];

const folder = (id) => button("Mở thư mục", () => act(() => post("open-folder", { id }), "Đã mở thư mục."));
const backup = (id) => button("Sao lưu", () => act(async () => `Đã sao lưu vào ${await post("backup", { id })}`).then((ok) => ok && show()));

async function list() {
  const videos = await get("videos");
  return [h("h1", { tabIndex: -1 }, "Video của tôi"),
    !videos.length && h("p", {}, "Chưa có video nào. Mở trợ lý, kéo file quay vào và nói: “làm video mới từ file này”."),
    ...videos.map((video) => h("section", { className: "video", "data-id": video.id },
      h("div", { className: "about" }, h("h2", {}, video.title), h("p", {}, video.step), video.final && h("small", {}, video.backed_up ? "Đã sao lưu" : "Bản cuối chưa sao lưu")),
      h("div", { className: "buttons" }, video.draft && h("a", { href: `#videos/${encodeURIComponent(video.id)}`, className: "button main", ariaLabel: `Xem và xuất: ${video.title}` }, "Xem và xuất"),
        folder(video.id), video.final && !video.backed_up && backup(video.id))))];
}

async function review(id) {
  const found = await get("review", { id }), boxes = TICKS.map(([value]) => h("input", { type: "checkbox", value, onchange: () => tell() }));
  const why = h("p", { id: "why" }), missing = () => boxes.filter((box) => !box.checked).length;
  const go = button("Xuất bản cuối", async () => {
    if (go.ariaDisabled === "true") return;
    go.ariaDisabled = "true";
    if (await act(() => post("export", { id, sha: found.sha, ticks: boxes.map((box) => box.value) }), "Đã xuất bản cuối. Bấm “Mở thư mục”, file nằm trong output/final.mp4.")) show();
    else tell();
  }, { className: "main" });
  go.setAttribute("aria-describedby", "why");
  function tell() {
    const left = missing();
    go.ariaDisabled = String(Boolean(left || found.problems.length));
    why.textContent = found.problems.length ? "Chưa xuất được vì còn việc phải sửa ở trên." : left ? `Còn ${left} ô chưa tích.` : "Đủ điều kiện xuất.";
  }
  tell();
  const said = (row) => h("li", {}, h("p", {}, row.said), h("p", { className: "from" }, row.claim && h("span", {}, row.claim),
    row.source_url ? h("span", {}, "Nguồn: ", source(row.source_url, row.source_locator)) : h("strong", {}, "Chưa có nguồn")));
  return [h("a", { href: "#videos" }, "← Tất cả video"), h("h1", { tabIndex: -1 }, "Xem và xuất"),
    h("div", { className: "review" },
      h("div", { className: "watch" }, found.draft && h("video", { controls: true, preload: "metadata", playsInline: true, src: `/file?path=${encodeURIComponent(`episodes/${id}/${found.draft}`)}&v=${found.sha}` })),
      h("div", {},
        found.problems.length > 0 && h("section", { className: "problems" }, h("h2", {}, "Phải sửa trước khi xuất"), h("ul", {}, found.problems.map((one) => h("li", {}, one)))),
        h("section", {}, h("h2", {}, "Câu y khoa và nguồn"), found.sentences.length ? h("ol", { className: "said" }, found.sentences.map(said)) : h("p", {}, "Video này chưa ghi câu y khoa nào."),
          found.unsourced.length > 0 && h("details", {}, h("summary", {}, `${found.unsourced.length} câu không có thông tin y khoa`),
            h("ul", {}, found.unsourced.map((row) => h("li", {}, row.said, " ", h("small", {}, row.reason)))))),
        h("section", { className: "ticks" }, h("h2", {}, "Bạn tự duyệt"), TICKS.map(([, text], n) => h("label", {}, boxes[n], text)),
          h("div", { className: "buttons" }, go, folder(id)), why)))];
}

export const draw = (id) => id ? review(id) : list();
