// 统一 API 读/写封装。
// 释票链路的错误体是 FastAPI 的 {"detail": {"错码": ..., "消息": ..., "核证": {...}}}，
// 这里把它提升为 APIError，页面可把错码条与核证面板同屏渲染。

export class APIError extends Error {
  constructor(status, detail, raw) {
    const d = detail && typeof detail === "object" ? detail : null;
    const 错码 = (d && d.错码) || "";
    const 消息 =
      (d && d.消息) ||
      (typeof detail === "string" && detail) ||
      (typeof raw === "string" && raw) ||
      `HTTP ${status}`;
    super(错码 ? `[${错码}] ${消息}` : String(消息));
    this.name = "APIError";
    this.status = status;
    this.detail = d || detail;
    this.错码 = 错码;
    this.核证 = (d && d.核证) || null;
  }
}

async function 读体(r) {
  const t = await r.text();
  if (!t) return null;
  try {
    return JSON.parse(t);
  } catch {
    return t;
  }
}

function 抛错(r, data) {
  const detail =
    data && typeof data === "object" && "detail" in data ? data.detail : data;
  throw new APIError(r.status, detail, data);
}

export async function get(path) {
  const r = await fetch(path);
  const data = await 读体(r);
  if (!r.ok) 抛错(r, data);
  return data;
}

export async function post(path, body = {}) {
  const r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await 读体(r);
  if (!r.ok) 抛错(r, data);
  return data;
}
