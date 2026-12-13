// Модуль клиента REST API: единственная точка обращения клиентской части к серверной.
const BASE = "/api";

export class ApiError extends Error {
  status: number;
  field?: string | null;
  constructor(message: string, status: number, field?: string | null) {
    super(message);
    this.status = status;
    this.field = field;
  }
}

let onUnauthorized: () => void = () => {};
export function setUnauthorizedHandler(fn: () => void) {
  onUnauthorized = fn;
}

export function getToken(): string | null {
  try {
    return sessionStorage.getItem("token");
  } catch {
    return null;
  }
}
export function setToken(token: string | null) {
  try {
    if (token) sessionStorage.setItem("token", token);
    else sessionStorage.removeItem("token");
  } catch {
    /* хранилище недоступно */
  }
}

async function send(method: string, path: string, body?: unknown): Promise<Response> {
  const headers: Record<string, string> = {};
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let res: Response;
  try {
    res = await fetch(BASE + path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  } catch {
    throw new ApiError("Сервер недоступен. Проверьте подключение и повторите попытку.", 0);
  }
  if (!res.ok) {
    let detail = "Не удалось выполнить операцию. Попробуйте еще раз.";
    let field: string | null = null;
    try {
      const data = await res.json();
      if (data.detail) detail = data.detail;
      field = data.field ?? null;
    } catch {
      /* ответ без тела */
    }
    if (res.status === 401 && path !== "/auth/login") onUnauthorized();
    if (res.status === 403 && detail.startsWith("Не удалось")) detail = "Недостаточно прав для выполнения операции.";
    if (res.status >= 500 && res.status !== 503) detail = "Внутренняя ошибка сервера. Повторите попытку позже.";
    throw new ApiError(detail, res.status, field);
  }
  return res;
}

export async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await send(method, path, body);
  return (await res.json()) as T;
}

export async function requestBinary(path: string): Promise<{ blob: Blob; filename: string }> {
  const res = await send("GET", path);
  const cd = res.headers.get("Content-Disposition") || "";
  const m = cd.match(/filename="([^"]+)"/);
  return { blob: await res.blob(), filename: m ? m[1] : "report" };
}

export function qs(params: Record<string, string | number | null | undefined>): string {
  const p = Object.entries(params).filter(([, v]) => v !== null && v !== undefined && v !== "");
  return p.length ? "?" + p.map(([k, v]) => `${k}=${encodeURIComponent(String(v))}`).join("&") : "";
}
