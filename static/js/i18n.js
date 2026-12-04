// Keep interface text and spoken-language preferences in one place.
const rows = {
  workspace: ["Workspace", "कार्यस्थल", "Workspace"],
  samples: ["Sample notebooks", "नमूना कॉपियाँ", "Sample notebooks"],
  offline: ["Offline demo", "ऑफ़लाइन डेमो", "Offline demo"],
  live: ["Live tutor", "लाइव शिक्षक", "Live tutor"],
  setup: ["Setup needed", "सेटअप चाहिए", "Setup chahiye"],
  grade: [
    "CLASS 10 MATHS TUTOR",
    "कक्षा १० गणित शिक्षक",
    "CLASS 10 MATHS TUTOR",
  ],
  hero: ["Let’s look at", "चलो देखें", "Chalo dekhein"],
  working: ["your working.", "तुम्हारा हल।", "tumhara hal."],
  intro: [
    "Bring your question and the steps you tried. AnkhaBodha reads your notebook, spots where things changed, and helps you find your own fix.",
    "सवाल और अपने कदम दिखाओ। AnkhaBodha तुम्हारी कॉपी पढ़कर उस लाइन पर मदद करेगा जहाँ सोच बदली।",
    "Sawaal aur apne steps dikhao. AnkhaBodha tumhari notebook padhega aur us line par madad karega jahan soch badli.",
  ],
  start: ["Start a notebook", "कॉपी शुरू करो", "Notebook shuru karo"],
  startSub: [
    "Add your question and your attempt together.",
    "सवाल और अपनी कोशिश साथ में जोड़ो।",
    "Sawaal aur apni koshish saath mein jodo.",
  ],
  upload: ["Upload photos", "फ़ोटो जोड़ो", "Photos jodo"],
  type: ["Type instead", "लिखकर बताओ", "Type karo"],
  drop: [
    "Drop your notebook photos here",
    "कॉपी की फ़ोटो यहाँ डालो",
    "Notebook photos yahan daalo",
  ],
  formats: [
    "JPG, PNG, WebP or HEIC · Up to 3 photos",
    "JPG, PNG, WebP या HEIC · अधिकतम ३ फ़ोटो",
    "JPG, PNG, WebP ya HEIC · 3 photos tak",
  ],
  gallery: ["Choose photos", "फ़ोटो चुनो", "Photos chuno"],
  camera: ["Take a photo", "फ़ोटो लो", "Photo lo"],
  private: [
    "Your notebook stays in memory for this session.",
    "तुम्हारी कॉपी इस सत्र की मेमोरी में रहती है।",
    "Tumhari notebook is session ki memory mein rehti hai.",
  ],
  sampleSub: [
    "Pick a page and try a guided session.",
    "एक पन्ना चुनकर अभ्यास करो।",
    "Ek page chun kar practice karo.",
  ],
  browse: ["Browse all samples", "सभी नमूने देखो", "Saare samples dekho"],
  question: ["Your question", "तुम्हारा सवाल", "Tumhara sawaal"],
  attempt: [
    "Your working · one step per line",
    "तुम्हारे कदम · हर लाइन में एक",
    "Tumhare steps · ek line mein ek",
  ],
  read: ["Read my notebook", "मेरी कॉपी पढ़ो", "Meri notebook padho"],
  readFailed: [
    "Your notebook is still here",
    "तुम्हारी कॉपी यहीं है",
    "Tumhari notebook yahin hai",
  ],
  retryRead: ["Retry reading", "फिर से पढ़ो", "Phir se padho"],
  readTimeout: [
    "Reading timed out. Please retry.",
    "पढ़ने में समय लग गया। फिर कोशिश करो।",
    "Reading ka samay khatam hua. Phir try karo.",
  ],
  uploadTimeout: [
    "The upload timed out. Try sending the photo again.",
    "फ़ोटो भेजने में समय लग गया। उसे फिर भेजो।",
    "Photo upload ka samay khatam hua. Phir bhejo.",
  ],
  reading: [
    "Reading your notebook…",
    "कॉपी पढ़ रहा हूँ…",
    "Notebook padh raha hoon…",
  ],
  solve: [
    "Solving the question independently…",
    "सवाल अलग से हल कर रहा हूँ…",
    "Sawaal alag se solve kar raha hoon…",
  ],
  diagnose: [
    "Checking your reasoning, line by line…",
    "हर लाइन की वजह जाँच रहा हूँ…",
    "Har line ka reason check kar raha hoon…",
  ],
  cancel: ["Cancel", "रद्द करो", "Cancel"],
  review: ["Check my reading", "मेरी पढ़ाई जाँचो", "Meri reading check karo"],
  reviewSub: [
    "Edit anything I misread before we look at the maths.",
    "गणित जाँचने से पहले गलत पढ़े शब्द ठीक करो।",
    "Maths check karne se pehle galat padhe words theek karo.",
  ],
  lines: [
    "Your transcribed lines",
    "तुम्हारी लिखी लाइनें",
    "Tumhari likhi lines",
  ],
  add: ["Add a line", "एक लाइन जोड़ो", "Line jodo"],
  confirm: ["Looks right", "पढ़ाई सही है", "Reading sahi hai"],
  retake: ["Start over", "फिर शुरू करो", "Phir shuru karo"],
  photo: ["Notebook page", "कॉपी का पन्ना", "Notebook page"],
  part: ["Choose a part", "भाग चुनो", "Part chuno"],
  choose: ["Choose…", "चुनो…", "Chuno…"],
  tutor: ["At your desk", "तुम्हारी मेज़ पर", "Tumhari desk par"],
  help: ["Help used", "ली गई मदद", "Madad li"],
  stuck: ["I’m stuck", "मैं अटक गया", "Samajh nahi aaya"],
  hint: ["Another hint", "एक और संकेत", "Ek aur hint"],
  simple: ["Say it simpler", "आसान शब्दों में", "Aasaan shabdon mein"],
  yourLine: ["Show my line", "मेरी लाइन दिखाओ", "Meri line dikhao"],
  send: ["Send", "भेजो", "Bhejo"],
  reply: ["Write your next step…", "अगला कदम लिखो…", "Agla step likho…"],
  askDoubt: [
    "Ask about any step…",
    "किसी भी कदम के बारे में पूछो…",
    "Kisi bhi step ke baare mein poochho…",
  ],
  locateLine: [
    "Locate this line on the photo",
    "यह लाइन फ़ोटो में दिखाओ",
    "Yeh line photo mein dikhao",
  ],
  drawBox: [
    "Drag a box around line {line}.",
    "लाइन {line} के चारों ओर बॉक्स बनाओ।",
    "Line {line} ke aas-paas box banao.",
  ],
  missingBox: [
    "I found line {line} in your working. If you can see it on the photo, you can mark its position.",
    "तुम्हारे हल में लाइन {line} मिली। अगर यह फ़ोटो में दिखती है, तो उसकी जगह दिखा सकते हो।",
    "Tumhare working mein line {line} mili. Agar photo mein dikh rahi hai, toh uski jagah dikha sakte ho.",
  ],
  done: ["Notebook summary", "कॉपी का सार", "Notebook ka saar"],
  new: ["New notebook", "नई कॉपी", "Nayi notebook"],
  twin: ["Try a twin problem", "जुड़वाँ सवाल आज़माओ", "Twin problem try karo"],
  twinTitle: ["A fresh problem", "एक नया सवाल", "Ek naya sawaal"],
  twinNumber: [
    "Twin problem {number} of 2",
    "अभ्यास सवाल {number} / 2",
    "Twin problem {number} / 2",
  ],
  preparingTwin: [
    "Preparing your next twin problem…",
    "अगला अभ्यास सवाल तैयार कर रहा हूँ…",
    "Agla twin problem bana raha hoon…",
  ],
  mastered: [
    "You carried the idea across.",
    "तुमने नए सवाल पर भी हल निकाला।",
    "Tumne naye sawaal par bhi idea lagaya.",
  ],
  fixed: [
    "You checked your reasoning.",
    "तुमने अपने तर्क की जाँच की।",
    "Tumne apni reasoning check ki.",
  ],
  checking: [
    "Checking your step…",
    "तुम्हारा कदम जाँच रहा हूँ…",
    "Tumhara step check ho raha hai…",
  ],
  reveal: ["Show the full solution", "पूरा हल दिखाओ", "Poora hal dikhao"],
  confirmReveal: [
    "Show all the remaining steps?",
    "बाकी सारे कदम दिखाएँ?",
    "Baaki saare steps dikhayein?",
  ],
  confirmNew: [
    "Start a new notebook and clear this session?",
    "यह सत्र हटाकर नई कॉपी शुरू करें?",
    "Yeh session hata kar nayi notebook shuru karein?",
  ],
  yes: ["Continue", "आगे बढ़ो", "Aage badho"],
  close: ["Close", "बंद करो", "Band karo"],
  back: ["Back to workspace", "कार्यस्थल पर लौटो", "Workspace par lauto"],
  footer: [
    "A maths notebook for Class 10",
    "कक्षा १० की गणित कॉपी",
    "Class 10 ki maths notebook",
  ],
  restart: [
    "That session expired. Start a new notebook.",
    "सत्र समाप्त हुआ। नई कॉपी शुरू करो।",
    "Session khatam hua. Nayi notebook shuru karo.",
  ],
  missing: [
    "This offline demo knows the sample notebooks. Open a sample, or configure live mode for your own work.",
    "ऑफ़लाइन डेमो नमूना कॉपियाँ पढ़ता है। अपनी कॉपी के लिए लाइव मोड चुनो।",
    "Offline demo sample notebooks padhta hai. Apni copy ke liye live mode chuno.",
  ],
  clear: ["Clear", "हटाओ", "Hatao"],
  sound: ["Sound line", "सही लाइन", "Sahi line"],
  marked: ["Check this line", "यह लाइन जाँचो", "Yeh line check karo"],
  follow: [
    "Follows the earlier line",
    "पिछली लाइन से निकला",
    "Pichhli line se nikla",
  ],
  inspect: [
    "Tap a line to inspect its transcription.",
    "लिखावट देखने के लिए लाइन छुओ।",
    "Transcription dekhne ke liye line tap karo.",
  ],
  notmath: [
    "I can’t see maths here. Retake the page or type the question and your steps.",
    "गणित साफ़ नहीं दिखा। नई फ़ोटो लो या सवाल और कदम लिखो।",
    "Maths saaf nahi dikha. Nayi photo lo ya sawaal aur steps likho.",
  ],
  modeInfo: [
    "Offline samples use curated responses. Live mode reads your own photos.",
    "ऑफ़लाइन नमूनों में तैयार जवाब हैं। लाइव मोड तुम्हारी अपनी फ़ोटो पढ़ता है।",
    "Offline samples mein curated replies hain. Live mode apni photos padhta hai.",
  ],
  shelf: [
    "Choose a sample notebook",
    "नमूना कॉपी चुनो",
    "Sample notebook chuno",
  ],
  examples: ["Sample", "नमूना", "Sample"],
  attach: ["Attach fixed work", "ठीक किया हल जोड़ो", "Fixed work jodo"],
  privacy: ["Session privacy", "सत्र की गोपनीयता", "Session privacy"],
  nice: [
    "All your written steps checked out.",
    "तुम्हारी सभी लाइनें सही थीं।",
    "Tumhari saari lines sahi thi.",
  ],
  quality: ["Photo quality", "फ़ोटो की गुणवत्ता", "Photo quality"],
  uncertain: [
    "Please check this reading",
    "इसे जाँच लो",
    "Is reading ko check karo",
  ],
  move: ["Move earlier", "पहले लाओ", "Pehle lao"],
  readAloud: ["Read aloud", "बोलकर पढ़ो", "Bolkar padho"],
  reviewLines: [
    "Review the lines below",
    "नीचे की लाइनें देखो",
    "Neeche ki lines dekho",
  ],
  helpTitle: ["Tutor notes", "शिक्षक के नोट्स", "Tutor notes"],
  usedReveal: [
    "You opened the full solution.",
    "तुमने पूरा हल देखा।",
    "Tumne poora solution dekha.",
  ],
  retry: ["Please try again.", "फिर कोशिश करो।", "Phir try karo."],
};
export const langIndex = { en: 0, hi: 1, hinglish: 2 };
export let language = "en";
export function setLanguage(value) {
  language = value in langIndex ? value : "en";
  document.documentElement.lang =
    language === "hinglish" ? "hi-Latn" : language;
}
export function t(key) {
  return rows[key]?.[langIndex[language]] ?? rows[key]?.[0] ?? key;
}

const errorGroups = [
  [
    ["format", "illegible", "tiny", "pixels", "large", "count"],
    "साफ़ और छोटी फ़ोटो चुनो या अपनी लाइनें लिखो।",
    "Saaf aur chhoti photo chuno ya apni lines type karo.",
  ],
  [
    ["input", "empty", "request"],
    "सवाल और लिखे कदम जाँचकर फिर भेजो।",
    "Sawaal aur steps check karke phir bhejo.",
  ],
  [
    ["not_ready", "provider_config", "provider_access", "provider_model"],
    "लाइव मोड के लिए सर्वर की कुंजी और मॉडल जाँचो। अभी नमूना कॉपी चुन सकते हो।",
    "Live mode ke liye server key aur model check karo. Abhi sample notebook chun sakte ho.",
  ],
  [
    ["provider_quota"],
    "मॉडल की उपयोग सीमा पूरी हो गई है। प्रोजेक्ट का कोटा जाँचो या सीमा रीसेट होने पर फिर कोशिश करो।",
    "Model ki usage limit poori ho gayi hai. Project ka quota check karo ya limit reset hone par phir try karo.",
  ],
  [
    ["provider_timeout"],
    "मॉडल से समय पर जवाब नहीं मिला। फिर कोशिश करो।",
    "Model ne samay par jawab nahi diya. Phir try karo.",
  ],
  [
    ["rate", "provider_busy", "capacity", "provider_output", "retry"],
    "अपनी कॉपी यहीं है। थोड़ी देर बाद फिर कोशिश करो।",
    "Tumhari notebook yahin hai. Thodi der mein phir try karo.",
  ],
  [
    ["phase", "twin_unverified"],
    "मौजूदा कदम पर लौटो या नई कॉपी शुरू करो।",
    "Current step par lauto ya nayi notebook shuru karo.",
  ],
  [
    ["image", "missing", "sample", "origin"],
    "कार्यस्थल खोलकर पन्ना फिर चुनो।",
    "Workspace kholkar page phir chuno.",
  ],
];
export function errorText(code, fallback) {
  if (code === "cache_miss") return t("missing");
  if (language === "en") return fallback || t("retry");
  const group = errorGroups.find((row) => row[0].includes(code));
  return group?.[langIndex[language]] || t("retry");
}
export function qualityTip(key) {
  const tips = {
    dark: [
      "Turn on a light or move nearer a window.",
      "लाइट जलाओ या खिड़की के पास जाओ।",
      "Light jalao ya khidki ke paas jao.",
    ],
    blurry: [
      "Hold the camera steady and focus on the writing.",
      "कैमरा स्थिर रखकर लिखावट पर फ़ोकस करो।",
      "Camera steady rakhkar writing par focus karo.",
    ],
    cropped: [
      "Include the whole question and every attempted line.",
      "पूरा सवाल और अपनी सारी लाइनें दिखाओ।",
      "Poora sawaal aur apni saari lines dikhao.",
    ],
    glare: [
      "Tilt the page away from the glare.",
      "चमक हटाने के लिए पन्ना थोड़ा झुकाओ।",
      "Glare hatane ke liye page thoda jhukao.",
    ],
    faint_pencil: [
      "Try stronger side lighting.",
      "बगल से थोड़ी तेज़ रोशनी डालो।",
      "Side se thodi tez light daalo.",
    ],
  };
  return tips[key]?.[langIndex[language]] || key.replaceAll("_", " ");
}
