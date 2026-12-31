export function setText(node, text) {
  if (node.textContent !== String(text)) node.textContent = String(text);
}

export function validDate(value) {
  const parsed = value ? new Date(value) : null;
  return parsed && Number.isFinite(parsed.getTime()) ? parsed : null;
}

export const finite = Number.isFinite;

export function age(value, now = Date.now()) {
  const date = validDate(value);
  if (!date) return null;
  const seconds = Math.max(0, Math.floor((now - date.getTime()) / 1000));
  if (seconds < 60) return "just now";
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours} hr ago`;
  return `${Math.floor(hours / 24)} days ago`;
}

export function sameOriginUrl(value, location, errorMessage) {
  const url = new URL(value, location.href);
  if (url.origin !== location.origin || !/^https?:$/.test(url.protocol)) throw new Error(errorMessage);
  return url.href;
}
