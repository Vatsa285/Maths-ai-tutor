// Build safe DOM nodes, accessible controls and typeset maths without parsing user HTML.
import { t } from "./i18n.js";
export function e(tag, cls = "", text = "") {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text) n.textContent = text;
  return n;
}
const paths = {
  book: "M3 5 Q8 3 12 6 Q16 3 21 5 V19 Q16 17 12 20 Q8 17 3 19 Z M12 6 V20",
  camera:
    "M3 7 H7 L9 4 H15 L17 7 H21 V20 H3 Z M16 13 A4 4 0 1 1 8 13 A4 4 0 1 1 16 13",
  gallery: "M3 4 H21 V20 H3 Z M4 17 L9 11 L13 15 L16 12 L21 17 M16 8 h.01",
  pen: "M4 20 L5 15 L16 4 Q18 2 20 4 Q22 6 20 8 L9 19 Z M14 6 L18 10",
  arrow: "M4 12 H20 M14 6 L20 12 L14 18",
  chevron: "M9 5 L16 12 L9 19",
  lock: "M6 10 H18 V21 H6 Z M8 10 V7 A4 4 0 0 1 16 7 V10 M12 14 V17",
  upload: "M4 15 V20 H20 V15 M12 16 V3 M7 8 L12 3 L17 8",
  file: "M5 2 H15 L20 7 V22 H5 Z M15 2 V7 H20 M8 12 H17 M8 16 H15",
  stack: "M3 7 L12 3 L21 7 L12 11 Z M3 12 L12 16 L21 12 M3 17 L12 21 L21 17",
  close: "M6 6 L18 18 M6 18 L18 6",
  plus: "M12 4 V20 M4 12 H20",
  check: "M4 12 L9 17 L20 6",
  send: "M3 3 L22 12 L3 21 L7 12 Z M7 12 H21",
  sound: "M3 9 H7 L12 5 V19 L7 15 H3 Z M16 8 Q20 12 16 16",
  info: "M12 10 V17 M12 7 h.01",
};
export function icon(name, size = 20) {
  const c = e("canvas", "icon");
  c.width = c.height = size * 2;
  c.style.width = c.style.height = size + "px";
  c.setAttribute("aria-hidden", "true");
  const g = c.getContext("2d");
  g.scale(size / 12, size / 12);
  g.lineWidth = 1.7;
  g.lineCap = g.lineJoin = "round";
  g.strokeStyle = "#323f3d";
  g.stroke(new Path2D(paths[name] || paths.file));
  return c;
}
export function button(label, fn, cls = "secondary", sym) {
  const b = e("button", cls);
  b.type = "button";
  if (sym) b.append(icon(sym, 17));
  b.append(document.createTextNode(label));
  b.onclick = fn;
  return b;
}
export function section(title, sub) {
  const h = e("div", "section-heading");
  h.append(e("h2", "", title));
  if (sub) h.append(e("p", "muted", sub));
  return h;
}
export function math(parent, text, plain = false) {
  const parts = plain ? [text] : text.split(/(\$[^$\n]+\$)/g);
  for (const part of parts) {
    if (!part) continue;
    if ((plain || part.startsWith("$")) && window.katex) {
      const span = e("span");
      let tex = plain ? part : part.slice(1, -1);
      tex = tex
        .replaceAll("²", "^2")
        .replaceAll("³", "^3")
        .replaceAll("×", "\\times ")
        .replaceAll("±", "\\pm ")
        .replaceAll("−", "-");
      try {
        window.katex.render(tex, span, {
          throwOnError: true,
          trust: false,
          output: "htmlAndMathml",
          maxExpand: 100,
        });
        parent.append(span);
        continue;
      } catch {}
    }
    for (const token of part.split(/(\*\*[^*\n]+\*\*|\*[^*\n]+\*)/g)) {
      if (token.startsWith("**") && token.endsWith("**"))
        parent.append(e("strong", "", token.slice(2, -2)));
      else if (token.length > 2 && token.startsWith("*") && token.endsWith("*"))
        parent.append(e("em", "", token.slice(1, -1)));
      else parent.append(document.createTextNode(token));
    }
  }
}
export function field(label, value = "", rows = 2) {
  const l = e("label", "field");
  l.append(e("span", "field-name", label));
  const input = e("textarea");
  input.rows = rows;
  input.value = value;
  l.append(input);
  return [l, input];
}
export function modal(title, body, buttons = []) {
  const d = document.querySelector("#dialog"),
    box = document.querySelector("#dialog-body");
  box.replaceChildren();
  const top = e("div", "dialog-heading");
  top.append(
    e("h2", "", title),
    button(t("close"), () => d.close(), "textbtn", "close"),
  );
  box.append(top, body, ...buttons);
  if (!d.open) d.showModal();
}
export function notify(msg) {
  const box = document.querySelector("#notice");
  box.replaceChildren(
    document.createTextNode(msg),
    button(t("close"), () => (box.hidden = true), "textbtn", "close"),
  );
  box.hidden = false;
  box.focus();
}
export function storage(which, method, key, value) {
  try {
    return window[which][method](key, value);
  } catch {
    return null;
  }
}
