export const API_BASE_URL = "https://213-136-78-117.sslip.io";
export async function apiRequest<T = any>(
  url: string,
  method = "GET",
  body: any = null
): Promise<{ ok: boolean; data?: T; error?: string; status?: number;[key: string]: any }> {
  const fullUrl = url.startsWith("http") ? url : `${API_BASE_URL}${url}`;
  const token = localStorage.getItem("admin_token") || localStorage.getItem("access_token");
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const opts: RequestInit = {
    method,
    headers,
    credentials: "include",
  };
  if (body) {
    opts.body = JSON.stringify(body);
  }

  try {
    const res = await fetch(fullUrl, opts);
    if (res.status === 401) {
      localStorage.removeItem("admin_token");
      window.dispatchEvent(new Event("auth_unauthorized"));
      return { ok: false, error: "Unauthorized", status: 401 };
    }
    const text = await res.text();
    try {
      const json = JSON.parse(text);
      return json;
    } catch {
      return {
        ok: false,
        error: `Server error (${res.status}): ${text.substring(0, 100)}`,
        status: res.status,
      };
    }
  } catch (err: any) {
    return { ok: false, error: err.message || "Network error" };
  }
}
