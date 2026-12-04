// Connect UI transitions to real server events and preserve actionable error messages.
import { t } from "./i18n.js";
function error(data) {
  const err = new Error(data?.message || t("retry"));
  err.code = data?.code;
  return err;
}
export async function api(url, method = "GET", body, signal) {
  const r = await fetch(url, {
    method,
    signal,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  const result = await r.json();
  if (!r.ok) throw error(result.error);
  return result;
}
export function upload(form, progress, signal) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/api/sessions");
    xhr.responseType = "json";
    xhr.timeout = 120000;
    xhr.upload.onprogress = (evt) => {
      if (evt.lengthComputable) progress(evt.loaded / evt.total);
    };
    xhr.onload = () =>
      xhr.status >= 200 && xhr.status < 300
        ? resolve(xhr.response)
        : reject(error(xhr.response?.error));
    xhr.onerror = () => reject(error());
    xhr.ontimeout = () => reject(new Error(t("uploadTimeout")));
    xhr.onabort = () => reject(new DOMException("Cancelled", "AbortError"));
    signal?.addEventListener("abort", () => xhr.abort(), { once: true });
    xhr.send(form);
  });
}
export async function stream(url, body, onStage, signal) {
  const r = await fetch(url, {
    method: "POST",
    signal,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) throw error((await r.json()).error);
  const reader = r.body.getReader(),
    decoder = new TextDecoder();
  let pending = "",
    result;
  while (true) {
    const chunk = await reader.read();
    pending += decoder
      .decode(chunk.value, { stream: !chunk.done })
      .replaceAll("\r", "");
    let split;
    while ((split = pending.indexOf("\n\n")) >= 0) {
      const lines = pending.slice(0, split).split("\n");
      pending = pending.slice(split + 2);
      const type = lines[0].slice(7),
        data = JSON.parse(lines[1].slice(6));
      if (type === "error") throw error(data);
      if (type === "stage") onStage?.(data);
      if (type === "result") result = data;
    }
    if (chunk.done) break;
  }
  if (!result) throw error();
  return result;
}
export async function compress(file) {
  const url = URL.createObjectURL(file);
  try {
    const img = new Image();
    img.src = url;
    await img.decode();
    const factor = Math.min(1, 1600 / Math.max(img.width, img.height));
    const c = document.createElement("canvas");
    c.width = Math.round(img.width * factor);
    c.height = Math.round(img.height * factor);
    c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
    const blob = await new Promise((r) => c.toBlob(r, "image/jpeg", 0.87));
    return blob ? new File([blob], "page.jpg", { type: "image/jpeg" }) : file;
  } catch {
    return file;
  } finally {
    URL.revokeObjectURL(url);
  }
}
export function turnId() {
  return (
    crypto.randomUUID?.() ||
    Date.now().toString(36) + Math.random().toString(36).slice(2)
  );
}
