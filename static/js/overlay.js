// Keep the active error anchored to its original page as the notebook is resized.
import { button, e } from "./ui.js";
import { t } from "./i18n.js";

export function marks(session, mark) {
  const region = e("div", "marks");
  const steps = session.read.steps;
  const active =
    session.phase === "tutor" && session.diagnosis?.verdict === "incorrect"
      ? steps.find((step) => step.id === session.diagnosis.first_error_step)
      : null;
  if (active && !active.bbox && session.images.length && mark) {
    region.append(
      e("p", "warning", t("missingBox").replace("{line}", active.id)),
    );
  }
  session.images.forEach((url, index) => {
    const figure = e("figure", "sheet"),
      wrap = e("div", "photo-wrap");
    const surface = e("div", "photo-surface"),
      img = e("img");
    const caption = e("figcaption", "", t("photo") + " " + (index + 1));
    img.alt = caption.textContent;
    img.src = url;
    surface.append(img);
    if (active?.image_index === index && active.bbox) {
      const [left, top, right, bottom] = active.bbox;
      const box = e("button", "mistake-box");
      box.type = "button";
      box.dataset.step = String(active.id);
      box.setAttribute("aria-label", t("marked") + " " + active.id);
      positionBox(box, [left, top, right, bottom]);
      box.onclick = () => {
        caption.textContent = active.id + " · " + active.text;
      };
      surface.append(box);
    }
    // Unmarked lines can still be inspected during transcription review.
    img.onclick = (event) => {
      const bounds = img.getBoundingClientRect();
      const x = (event.clientX - bounds.left) / bounds.width;
      const y = (event.clientY - bounds.top) / bounds.height;
      const line = steps.find(
        ({ image_index, bbox }) =>
          image_index === index &&
          bbox &&
          bbox[0] <= x &&
          x <= bbox[2] &&
          bbox[1] <= y &&
          y <= bbox[3],
      );
      if (line) caption.textContent = line.id + " · " + line.text;
    };
    wrap.append(surface);
    figure.append(wrap, caption);
    if (active && !active.bbox && mark) {
      figure.append(
        button(
          t("locateLine"),
          () =>
            selectBox(surface, caption, active.id, (box) =>
              mark(active.id, index, box),
            ),
          "textbtn",
        ),
      );
    }
    region.append(figure);
  });
  if (steps.length) {
    const list = e("ol", "line-list");
    for (const step of steps) {
      const marked = step.id === active?.id;
      const item = e("li", marked ? "marked" : "");
      item.append(
        e("span", "line-id", String(step.id)),
        e("span", "", step.text),
      );
      if (marked) {
        item.dataset.step = String(step.id);
        item.setAttribute("aria-current", "step");
        item.append(e("small", "", t("marked")));
      }
      list.append(item);
    }
    region.append(list);
  }
  return region;
}

function positionBox(box, [left, top, right, bottom]) {
  box.style.left = left * 100 + "%";
  box.style.top = top * 100 + "%";
  box.style.width = (right - left) * 100 + "%";
  box.style.height = (bottom - top) * 100 + "%";
}

function selectBox(surface, caption, line, save) {
  if (surface.classList.contains("select-box")) return;
  surface.classList.add("select-box");
  const hint = t("drawBox").replace("{line}", line);
  caption.textContent = hint;
  const box = e("div", "mistake-box selection");
  box.hidden = true;
  surface.append(box);
  let start, selection;
  function point(event) {
    const bounds = surface.getBoundingClientRect();
    const clamp = (value) => Math.min(1, Math.max(0, value));
    return [
      clamp((event.clientX - bounds.left) / bounds.width),
      clamp((event.clientY - bounds.top) / bounds.height),
    ];
  }
  surface.onpointerdown = (event) => {
    if (event.button !== 0 || start) return;
    start = point(event);
    selection = null;
    surface.setPointerCapture(event.pointerId);
  };
  surface.onpointermove = (event) => {
    if (!start || !surface.hasPointerCapture(event.pointerId)) return;
    const [x, y] = point(event);
    selection = [
      Math.min(x, start[0]),
      Math.min(y, start[1]),
      Math.max(x, start[0]),
      Math.max(y, start[1]),
    ];
    box.hidden = false;
    positionBox(box, selection);
  };
  surface.onpointercancel = () => {
    start = null;
    box.hidden = true;
  };
  surface.onpointerup = () => {
    start = null;
    if (
      !selection ||
      selection[2] - selection[0] < 0.01 ||
      selection[3] - selection[1] < 0.01
    ) {
      box.hidden = true;
      return;
    }
    save(selection);
  };
}
