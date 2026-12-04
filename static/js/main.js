// Coordinate capture, transcription review, tutorial turns and reload recovery.
import { api, upload, stream, compress, turnId } from "./api.js";
import {
  e,
  button,
  field,
  section,
  icon,
  math,
  modal,
  notify,
  storage,
} from "./ui.js";
import { drawNotebook } from "./art.js";
import { marks } from "./overlay.js";
import { renderChat } from "./chat.js";
import { t, setLanguage, language, errorText, qualityTip } from "./i18n.js";
const root = document.querySelector("main"),
  lang = document.querySelector("#language");
let cfg,
  s = null,
  files = [],
  typed = false,
  draftQ = "",
  draftSteps = "",
  busy = false,
  controller = null,
  edit = null,
  pending = null,
  practiceAttempted = null;
const saved = (v) =>
  storage("sessionStorage", v ? "setItem" : "removeItem", "kalam-session", v);
function header() {
  lang.value = language;
  document.querySelector("#nav-home").textContent = t("workspace");
  document.querySelector("#nav-samples").textContent = t("samples");
  document.querySelector("#footer-text").textContent = t("footer");
  const status = document.querySelector("#mode");
  status.textContent = t(
    cfg?.mode === "replay" ? "offline" : cfg?.ready ? "live" : "setup",
  );
  status.title = cfg?.reason || t("modeInfo");
}
async function changeLang(v) {
  if (busy) return;
  if (s) await api(base() + "/language", "POST", { language: v });
  setLanguage(v);
  storage("localStorage", "setItem", "kalam-language", v);
  header();
  if (s) await restore();
  else home();
}
lang.onchange = () => run(() => changeLang(lang.value), false);
function base() {
  return "/api/sessions/" + s.session_id;
}
function showError(err) {
  if (err.name === "AbortError") return;
  if (err.code === "expired") {
    saved(null);
    s = null;
    home();
    notify(t("restart"));
    return;
  }
  notify(errorText(err.code, err.message));
}
async function run(fn, lock = true) {
  if (lock && busy) return;
  try {
    if (lock) {
      busy = true;
      root.setAttribute("aria-busy", "true");
      root.inert = true;
    }
    await fn();
  } catch (err) {
    showError(err);
  } finally {
    if (lock) {
      busy = false;
      root.inert = false;
      root.removeAttribute("aria-busy");
    }
  }
}
function decision(text, fn) {
  const d = document.querySelector("#dialog");
  const p = e("p", "", text);
  modal(t("workspace"), p, [
    button(
      t("yes"),
      () => {
        d.close();
        fn();
      },
      "primary",
    ),
  ]);
}
async function reset() {
  if (s) {
    await api(base(), "DELETE");
  }
  saved(null);
  s = null;
  edit = null;
  pending = null;
  files = [];
  draftQ = draftSteps = "";
  home();
}
const resetAsk = () =>
  s ? decision(t("confirmNew"), () => run(reset)) : home();
document.querySelector(".brand").onclick = (ev) => {
  ev.preventDefault();
  resetAsk();
};
document.querySelector("#nav-home").onclick = resetAsk;
document.querySelector("#nav-samples").onclick = () =>
  s
    ? decision(t("confirmNew"), () =>
        run(async () => {
          await reset();
          shelf();
        }),
      )
    : shelf();
function sampleRow(item, index) {
  const b = e("button", "sample-row");
  const formula = ["x²", "(a+b)²", "5x", "Σ"][Math.min(index, 3)];
  b.append(e("span", "sample-icon c" + (index % 3), formula));
  const copy = e("span", "sample-copy");
  copy.append(e("strong", "", item.title), e("small", "", item.question));
  b.append(copy, icon("chevron", 16));
  b.onclick = () => {
    document.querySelector("#dialog").close();
    start(item.id);
  };
  return b;
}
function shelf() {
  if (!cfg) return;
  const list = e("div", "shelf-list");
  cfg.samples.forEach((item, i) => list.append(sampleRow(item, i)));
  modal(t("shelf"), list);
}
function onFiles(list) {
  if (!list.length) return;
  const all = [...files, ...list];
  if (all.length > cfg.max_images) {
    notify(t("formats"));
    return;
  }
  files = all;
  typed = false;
  home();
}
function home() {
  header();
  document.querySelector("#nav-home").className = "active";
  root.replaceChildren();
  const hero = e("section", "hero"),
    words = e("div", "hero-words"),
    label = e("p", "eyebrow");
  label.append(e("span", "small-rule"), document.createTextNode(t("grade")));
  const h = e("h1");
  h.append(document.createTextNode(t("hero") + " "), e("em", "", t("working")));
  words.append(label, h, e("p", "intro", t("intro")));
  const art = e("div", "hero-art"),
    canvas = e("canvas");
  canvas.setAttribute("role", "img");
  canvas.setAttribute(
    "aria-label",
    "Notebook illustration with a red box around a sign error",
  );
  art.append(canvas);
  hero.append(words, art);
  root.append(hero);
  drawNotebook(canvas);
  const layout = e("div", "home-grid"),
    card = e("section", "card capture"),
    shelfCard = e("section", "card shelf");
  layout.append(card, shelfCard);
  root.append(layout);
  card.append(section(t("start"), t("startSub")));
  const tabs = e("div", "tabs");
  tabs.append(
    button(
      t("upload"),
      () => {
        typed = false;
        home();
      },
      !typed ? "tab selected" : "tab",
      "gallery",
    ),
    button(
      t("type"),
      () => {
        typed = true;
        home();
      },
      typed ? "tab selected" : "tab",
      "pen",
    ),
  );
  card.append(tabs);
  if (typed) {
    const [q, qi] = field(t("question"), draftQ, 2),
      [a, ai] = field(t("attempt"), draftSteps, 3);
    qi.oninput = () => (draftQ = qi.value);
    ai.oninput = () => (draftSteps = ai.value);
    card.append(
      q,
      a,
      button(t("read"), () => start(), "primary", "arrow"),
    );
  } else {
    const drop = e("div", "drop");
    drop.ondragover = (ev) => {
      ev.preventDefault();
      drop.classList.add("drag");
    };
    drop.ondragleave = () => drop.classList.remove("drag");
    drop.ondrop = (ev) => {
      ev.preventDefault();
      onFiles(ev.dataTransfer.files);
    };
    const circle = e("div", "drop-icon");
    circle.append(icon("upload", 24));
    drop.append(circle, e("h3", "", t("drop")), e("p", "muted", t("formats")));
    const buttons = e("div", "actions center");
    for (const [camera, label, cls, ic] of [
      [false, "gallery", "primary", "gallery"],
      [true, "camera", "secondary", "camera"],
    ]) {
      const file = e("input", "visually-hidden");
      file.type = "file";
      file.multiple = !camera;
      file.accept = "image/*";
      file.tabIndex = -1;
      file.setAttribute("aria-label", t(label));
      if (camera) file.setAttribute("capture", "environment");
      file.onchange = () => onFiles(file.files);
      buttons.append(
        file,
        button(t(label), () => file.click(), cls, ic),
      );
    }
    drop.append(buttons);
    card.append(drop);
    if (files.length) {
      const thumbs = e("div", "thumbs");
      files.forEach((f, i) => {
        const b = e("div", "thumb"),
          img = e("img");
        const url = URL.createObjectURL(f);
        img.onload = img.onerror = () => URL.revokeObjectURL(url);
        img.src = url;
        img.alt = f.name;
        b.append(
          img,
          e("small", "", f.name),
          button(
            t("clear"),
            () => {
              files.splice(i, 1);
              home();
            },
            "textbtn",
          ),
        );
        if (i)
          b.append(
            button(
              t("move"),
              () => {
                [files[i - 1], files[i]] = [files[i], files[i - 1]];
                home();
              },
              "textbtn",
            ),
          );
        thumbs.append(b);
      });
      card.append(
        thumbs,
        button(t("read"), () => start(), "primary", "arrow"),
      );
    }
  }
  const privacy = e("small", "privacy");
  privacy.append(icon("lock", 14), document.createTextNode(t("private")));
  card.append(privacy);
  const sh = e("div", "shelf-heading");
  sh.append(icon("book", 23), e("h2", "", t("samples")));
  shelfCard.append(sh, e("p", "muted", t("sampleSub")));
  cfg.samples.slice(0, 3).forEach((v, i) => shelfCard.append(sampleRow(v, i)));
  shelfCard.append(button(t("browse") + "  →", shelf, "browse"));
  if (cfg.mode === "replay" || !cfg.ready) {
    const info = e("p", "mode-info");
    info.append(
      icon("info", 15),
      document.createTextNode(cfg.reason || t("modeInfo")),
    );
    root.append(info);
  }
}
function progress(key) {
  root.inert = false;
  root.replaceChildren();
  const box = e("section", "card progress");
  box.append(e("div", "spinner"), e("h2", "", t(key)));
  box.setAttribute("aria-live", "polite");
  box.append(button(t("cancel"), () => controller?.abort(), "textbtn"));
  root.append(box);
  return box;
}
function start(sample) {
  run(async () => {
    controller = new AbortController();
    const sig = controller.signal;
    const form = new FormData();
    form.append("language", language);
    if (sample) form.append("sample", sample);
    else if (typed) {
      form.append("typed_question", draftQ);
      form.append("typed_steps", draftSteps);
    } else for (const f of files) form.append("images", await compress(f));
    const box = progress("reading");
    try {
      const newSession = await upload(
        form,
        (p) => {
          box.querySelector("h2").textContent =
            t("upload") + " · " + Math.round(p * 100) + "%";
        },
        sig,
      );
      s = newSession;
      saved(s.session_id);
    } catch (err) {
      home();
      throw err;
    }
    await readCurrent(controller);
  });
}
async function readCurrent(request) {
  progress("reading");
  let timedOut = false;
  const timer = setTimeout(
    () => {
      timedOut = true;
      request.abort();
    },
    (cfg.read_timeout_s + 10) * 1000,
  );
  try {
    await stream(base() + "/read", null, undefined, request.signal);
    await restore(request.signal);
  } catch (err) {
    if (err.code === "expired") throw err;
    if (timedOut)
      readScreen({ code: "provider_timeout", message: t("readTimeout") });
    else readScreen(err.name === "AbortError" ? null : err);
  } finally {
    clearTimeout(timer);
  }
}
function readScreen(err) {
  const box = e("section", "card progress");
  box.append(e("h2", "", t(err ? "readFailed" : "read")));
  if (err) {
    const message = e("p", "warning", errorText(err.code, err.message));
    message.setAttribute("role", "alert");
    box.append(message);
  }
  const actions = e("div", "actions center");
  actions.append(
    button(
      t(err ? "retryRead" : "read"),
      () =>
        run(async () => {
          controller = new AbortController();
          await readCurrent(controller);
        }),
      "primary",
    ),
    button(t("new"), resetAsk),
  );
  box.append(actions);
  root.replaceChildren(box);
}
async function restore(signal) {
  s = await api(base(), "GET", undefined, signal);
  header();
  if (s.phase === "read") readScreen();
  else if (s.phase === "confirm") review();
  else {
    chat();
    const practice = s.session_id + "|" + s.twins_solved;
    if (s.phase === "practice" && practice !== practiceAttempted) {
      practiceAttempted = practice;
      try {
        await openTwin(signal);
      } catch (err) {
        showError(err);
      }
    }
  }
}
async function openTwin(signal) {
  const waiting = e("p", "waiting", t("preparingTwin"));
  root.append(waiting);
  try {
    await api(base() + "/twin", "POST", undefined, signal);
    await restore(signal);
  } finally {
    waiting.remove();
  }
}
function review() {
  root.replaceChildren();
  const title = e("div", "inner-heading");
  title.append(
    e("p", "eyebrow", t("photo")),
    e("h1", "", t("review")),
    e("p", "muted", t("reviewSub")),
  );
  root.append(title);
  if (!edit) edit = JSON.parse(JSON.stringify(s.read));
  const grid = e("div", "session-grid"),
    left = e("section", "card"),
    right = e("section", "card");
  left.append(section(t("photo"), t("inspect")), marks(s));
  grid.append(left, right);
  root.append(grid);
  if (!s.read.legible || !s.read.is_maths)
    right.append(e("p", "warning", t("notmath")));
  for (const issue of new Set([...s.read.issues, ...s.quality.flat()]))
    right.append(e("p", "warning", t("quality") + " · " + qualityTip(issue)));
  const [ql, q] = field(t("question"), edit.question_text);
  q.oninput = () => (edit.question_text = q.value);
  right.append(ql);
  if (edit.has_diagram) right.append(e("p", "muted", t("uncertain")));
  let part = null;
  if (edit.parts.length) {
    const label = e("label", "field", t("part"));
    part = e("select");
    for (const v of ["", ...edit.parts]) {
      const opt = e("option", "", v || t("choose"));
      opt.value = v;
      part.append(opt);
    }
    part.value = edit.part || "";
    part.onchange = () => (edit.part = part.value);
    label.append(part);
    right.append(label);
  }
  right.append(e("h3", "", t("lines")));
  const pageSize = 25;
  const currentPage = Math.min(
    edit.page || 0,
    Math.max(0, Math.ceil(edit.steps.length / pageSize) - 1),
  );
  if (edit.steps.length > pageSize) {
    const pager = e("div", "actions");
    for (let i = 0; i < Math.ceil(edit.steps.length / pageSize); i++)
      pager.append(
        button(
          i * pageSize +
            1 +
            "–" +
            Math.min((i + 1) * pageSize, edit.steps.length),
          () => {
            edit.page = i;
            review();
          },
          i === currentPage ? "primary" : "secondary",
        ),
      );
    right.append(pager);
  }
  edit.steps.forEach((step, i) => {
    if (Math.floor(i / pageSize) !== currentPage) return;
    const group = e("div", "edit-line");
    const [label, inp] = field(String(i + 1), step.text, 1);
    const preview = e("small", "preview");
    function update() {
      math(preview, step.text, true);
    }
    update();
    inp.oninput = () => {
      step.text = inp.value;
      step.latex = null;
      step.uncertain = [];
      step.confidence = 1;
      preview.replaceChildren();
      update();
    };
    group.append(
      label,
      button(
        "×",
        () => {
          edit.steps.splice(i, 1);
          review();
        },
        "remove",
      ),
    );
    group.lastChild.setAttribute("aria-label", t("clear") + " " + (i + 1));
    right.append(group, preview);
    if (step.confidence < 0.7 || step.uncertain?.length)
      right.append(e("p", "warning", t("uncertain")));
    for (const span of step.uncertain || [])
      for (const alt of span.alternatives)
        right.append(
          button(
            alt,
            () => {
              step.text = step.text.replace(span.text, alt);
              step.uncertain = [];
              step.confidence = 1;
              review();
            },
            "chip",
          ),
        );
  });
  right.append(
    button(
      t("add"),
      () => {
        edit.steps.push({
          id: edit.steps.length + 1,
          text: "",
          image_index: -1,
        });
        edit.page = Math.floor((edit.steps.length - 1) / pageSize);
        review();
      },
      "textbtn",
      "plus",
    ),
  );
  const actions = e("div", "actions");
  actions.append(
    button(
      t("confirm"),
      () => {
        if (!q.value.trim() || (part && !part.value)) {
          notify(t("question") + " / " + t("part"));
          return;
        }
        run(async () => {
          controller = new AbortController();
          try {
            await stream(
              base() + "/confirm",
              {
                question: q.value,
                steps: edit.steps.filter((v) => v.text.trim()),
                part: edit.part || "",
              },
              (stage) => progress(stage),
              controller.signal,
            );
            edit = null;
            await restore();
          } catch (err) {
            if (err.name === "AbortError") await restore();
            else review();
            throw err;
          }
        });
      },
      "primary",
      "check",
    ),
    button(t("retake"), resetAsk),
  );
  right.append(actions);
}
function send(text, op) {
  if (!text.trim() && (op === "reply" || op === "twin/answer")) return;
  run(async () => {
    const round = op === "twin/answer" ? s.twins_solved + 1 : undefined;
    const key = op + "|" + round + "|" + text;
    if (!pending || pending.key !== key) pending = { key, id: turnId() };
    const waiting = e("p", "waiting", t("checking"));
    root.append(waiting);
    try {
      const turn = await api(base() + "/" + op, "POST", {
        turn_id: pending.id,
        text,
        twin_round: round,
        confirm: op === "reveal",
      });
      pending = null;
      await restore();
      if (turn.notice) notify("Only the first 2,000 characters were used.");
    } finally {
      waiting.remove();
    }
  });
}
function chat() {
  root.replaceChildren();
  renderChat(root, s, {
    send,
    mark: (step_id, image_index, bbox) =>
      run(async () => {
        await api(base() + "/mistake-location", "POST", {
          step_id,
          image_index,
          bbox,
        });
        await restore();
      }),
    twin: () => run(openTwin),
    reset: resetAsk,
    lang: changeLang,
    reveal: () => decision(t("confirmReveal"), () => send("", "reveal")),
    attach: async (f) => {
      try {
        const file = await compress(f),
          encoded = await new Promise((res, rej) => {
            const r = new FileReader();
            r.onload = () => res(r.result);
            r.onerror = rej;
            r.readAsDataURL(file);
          });
        return (
          await api(base() + "/photo-reply", "POST", {
            turn_id: turnId(),
            image: encoded,
          })
        ).text;
      } catch (err) {
        showError(err);
      }
    },
  });
  if (
    cfg.debug_panel &&
    new URLSearchParams(location.search).get("debug") === "1"
  ) {
    const d = e("details", "card debug");
    d.append(e("summary", "", "Under the hood"));
    d.ontoggle = async () => {
      if (d.open && !d.querySelector("pre"))
        d.append(
          e(
            "pre",
            "",
            JSON.stringify(await api("/api/debug/" + s.session_id), null, 2),
          ),
        );
    };
    root.append(d);
  }
}
async function boot() {
  setLanguage(storage("localStorage", "getItem", "kalam-language") || "en");
  cfg = await api("/api/config");
  header();
  const id = storage("sessionStorage", "getItem", "kalam-session");
  if (id) {
    s = { session_id: id };
    try {
      await restore();
      return;
    } catch (err) {
      if (err.code !== "expired") throw err;
      s = null;
      saved(null);
      notify(t("restart"));
    }
  }
  home();
}
boot().catch((err) => {
  showError(err);
  root.append(button(t("retry"), () => location.reload(), "primary"));
});
