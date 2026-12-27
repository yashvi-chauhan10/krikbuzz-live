const BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";
export type User = { id: string; name: string; email: string; role: "fan" | "admin" };

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}
// sessionStorage is cleared when the tab closes. It is still readable by injected scripts.
export const getToken = () => sessionStorage.getItem("token");
export const setToken = (t: string | null) => t ? sessionStorage.setItem("token", t) : sessionStorage.removeItem("token");

export async function api<T>(path: string, body?: unknown, method = body === undefined ? "GET" : "POST"): Promise<T> {
  const token = getToken();
  const res = await fetch(BASE + path, {
    method,
    headers: { "Content-Type": "application/json", ...(token && { Authorization: `Bearer ${token}` }) },
    body: body === undefined ? undefined : JSON.stringify(body),
  }).catch(() => { throw new ApiError(0, "Can't reach the server. Is the backend running?"); });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const d = data.detail;
    throw new ApiError(res.status, Array.isArray(d) ? d.map((e) => `${e.loc.at(-1)}: ${e.msg}`).join(". ") : d ?? "Something went wrong");
  }
  return data as T;
}
