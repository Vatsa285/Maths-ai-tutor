// Mark only validated boxes on the processed image used by the transcription model.
import { e, button, math } from "./ui.js";
import { t } from "./i18n.js";
export function marks(session) {
  const region = e("div", "marks");
  const d = session.diagnosis || {},
    steps = session.read.steps;
  function state(s) {
    return s.struck_out || s.kind === "scratch"
      ? "scratch"
      : s.id === d.first_error_step
        ? "marked"
        : d.sound_steps?.includes(s.id)
          ? "sound"
          : d.followthrough_steps?.includes(s.id)
            ? "follow"
            : "";
  }
  session.images.forEach((url, index) => {
    const figure = e("figure", "sheet"),
      wrap = e("div", "photo-wrap"),
      img = e("img"),
      canvas = e("canvas", "overlay"),
      caption = e("figcaption", "", t("photo") + " " + (index + 1));
    img.alt = t("photo") + " " + (index + 1);
    img.src = url;
    wrap.append(img, canvas);
    figure.append(wrap, caption);
    region.append(figure);
    const local = steps.filter((s) => s.image_index === index && s.bbox);
    function paint() {
      const w = img.naturalWidth,
        h = img.naturalHeight;
      if (!w) return;
      canvas.width = w;
      canvas.height = h;
      const g = canvas.getContext("2d");
      for (const s of local) {
        const [a, b, c, d] = s.bbox;
        const x = a * w,
          y = b * h,
          bw = (c - a) * w,
          bh = (d - b) * h,
          k = state(s);
        g.lineWidth = Math.max(2, w / 280);
        g.strokeStyle =
          k === "marked" ? "#ba4934" : k === "sound" ? "#327151" : "#607a85";
        g.fillStyle = k === "sound" ? "#81b98729" : "#ffffff09";
        g.setLineDash(k === "follow" ? [8, 7] : []);
        g.beginPath();
        if (k === "marked")
          g.ellipse(
            x + bw / 2,
            y + bh / 2,
            bw / 2 + w * 0.008,
            bh * 0.62,
            -0.028,
            0,
            Math.PI * 2,
          );
        else g.rect(x, y, bw, bh);
        g.fill();
        g.stroke();
        if (k === "sound") {
          g.beginPath();
          g.moveTo(x + bw + 6, y + bh * 0.5);
          g.lineTo(x + bw + 12, y + bh * 0.7);
          g.lineTo(x + bw + 24, y + bh * 0.25);
          g.stroke();
        }
      }
    }
    img.onload = paint;
    if (img.complete) paint();
    canvas.onclick = (ev) => {
      const r = canvas.getBoundingClientRect(),
        x = (ev.clientX - r.left) / r.width,
        y = (ev.clientY - r.top) / r.height;
      const line = local.find(
        (s) =>
          s.bbox[0] <= x && x <= s.bbox[2] && s.bbox[1] <= y && y <= s.bbox[3],
      );
      if (line) caption.textContent = line.id + " · " + line.text;
    };
  });
  if (steps.length) {
    const list = e("ol", "line-list");
    for (const s of steps) {
      const k = state(s),
        item = e("li", k);
      item.append(e("span", "line-id", String(s.id)), e("span", "", s.text));
      if (k)
        item.append(e("small", "", t(k === "scratch" ? "reviewLines" : k)));
      list.append(item);
    }
    region.append(list);
  }
  return region;
}
