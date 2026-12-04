// Render the learner's notebook alongside a gated conversation and practice summary.
import { e, button, field, math, section, icon } from "./ui.js";
import { marks } from "./overlay.js";
import { t, language } from "./i18n.js";
export function renderChat(root, s, actions) {
  const done = s.phase === "done",
    practice = s.phase === "practice",
    twin = s.phase === "twin";
  const head = e("div", "inner-heading");
  head.append(
    e("p", "eyebrow", t("workspace")),
    e(
      "h1",
      "",
      done ? t("done") : practice || twin ? t("twinTitle") : t("tutor"),
    ),
  );
  root.append(head);
  const grid = e("div", "session-grid"),
    notebook = e("section", "card"),
    chat = e("section", "card chat");
  grid.append(notebook, chat);
  root.append(grid);
  notebook.append(section(t("photo"), s.read.question_text));
  const details = e("details", "notebook-details");
  details.open =
    window.innerWidth >= 700 ||
    (s.phase === "tutor" && !!s.diagnosis?.first_error_step);
  details.append(e("summary", "", t("reviewLines")), marks(s, actions.mark));
  notebook.append(details);
  const top = e("div", "chat-title");
  top.append(
    e("h2", "", t("helpTitle")),
    e(
      "span",
      "meter",
      t("help") +
        " · " +
        s.help_used +
        "  " +
        "●".repeat(Math.min(8, s.help_used)) +
        "○".repeat(Math.max(0, 8 - s.help_used)),
    ),
  );
  chat.append(top);
  if (s.low_trust) chat.append(e("p", "warning", t("uncertain")));
  const thread = e("div", "thread");
  thread.setAttribute("aria-live", "polite");
  for (const m of s.messages) {
    const bubble = e("div", "bubble " + m.role);
    bubble.append(
      e(
        "b",
        "speaker",
        m.role === "tutor"
          ? "AnkhaBodha"
          : { en: "You", hi: "तुम", hinglish: "Tum" }[language],
      ),
    );
    const body = e("div");
    math(body, m.text);
    bubble.append(body);
    thread.append(bubble);
  }
  chat.append(thread);
  if (done) {
    const box = e("div", "finish");
    box.append(icon("check"), e("h3", "", t("mastered")));
    if (s.diagnosis.sound_steps.length)
      box.append(
        e(
          "p",
          "muted",
          t("sound") + " · " + s.diagnosis.sound_steps.join(", "),
        ),
      );
    if (s.solution_used) box.append(e("p", "muted", t("usedReveal")));
    if (s.diagnosis.first_error_step)
      box.append(
        e("p", "muted", t("marked") + " · " + s.diagnosis.first_error_step),
      );
    const buttons = e("div", "actions");
    buttons.append(button(t("new"), actions.reset));
    box.append(buttons);
    chat.append(box);
  }
  if (practice)
    chat.append(button(t("twin"), actions.twin, "secondary", "stack"));
  if (twin) {
    const twinbox = e("div", "twinbox"),
      problem = e("p");
    math(problem, s.twin);
    twinbox.append(
      e("b", "", t("twinNumber").replace("{number}", s.twins_solved + 1)),
      problem,
    );
    chat.append(twinbox);
  }
  const [form, input] = field(
    t(done || practice ? "askDoubt" : "reply"),
    "",
    2,
  );
  input.id = "reply";
  chat.append(form);
  const row = e("div", "actions");
  const send = () => actions.send(input.value, twin ? "twin/answer" : "reply");
  row.append(button(t("send"), send, "primary", "send"));
  const file = e("input", "visually-hidden");
  file.type = "file";
  file.accept = "image/*";
  file.setAttribute("aria-label", t("attach"));
  file.onchange = async () => {
    if (file.files[0]) {
      const text = await actions.attach(file.files[0]);
      if (text) input.value = text;
    }
  };
  if (!done && !practice)
    row.append(
      file,
      button(t("attach"), () => file.click(), "textbtn", "camera"),
    );
  chat.append(row);
  input.onkeydown = (ev) => {
    if (ev.key === "Enter" && (ev.ctrlKey || ev.metaKey)) send();
  };
  if (!twin && !done && !practice) {
    const chips = e("div", "chips");
    chips.append(
      button(t("stuck"), () => actions.send(t("stuck"), "reply"), "chip"),
      button(t("hint"), () => actions.send("", "hint"), "chip"),
      button(t("simple"), () => actions.send(t("simple"), "reply"), "chip"),
    );
    chips.append(
      button("हिन्दी", () => actions.lang("hi"), "chip"),
      button(
        t("yourLine"),
        () => {
          details.open = true;
          const target = details.querySelector(
            ".mistake-box, .line-list .marked",
          );
          (target || details).scrollIntoView({ block: "center" });
        },
        "chip",
      ),
    );
    if (s.can_reveal) chips.append(button(t("reveal"), actions.reveal, "chip"));
    chat.append(chips);
  }
  if ("speechSynthesis" in window)
    chat.append(
      button(
        t("readAloud"),
        () => {
          const u = new SpeechSynthesisUtterance(
            s.messages.filter((m) => m.role === "tutor").at(-1)?.text || "",
          );
          u.lang = language === "en" ? "en-IN" : "hi-IN";
          speechSynthesis.cancel();
          speechSynthesis.speak(u);
        },
        "textbtn",
        "sound",
      ),
    );
  thread.scrollTop = thread.scrollHeight;
}
