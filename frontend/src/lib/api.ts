// Thin fetch wrapper. Errors from the backend are {detail: {error: "<code>", ...}}.

export class ApiError extends Error {
  constructor(public status: number, public code: string, public extra: Record<string, any> = {}) {
    super(code);
  }
}

const TOKEN_KEY = 'korgon_token';
let token: string | null = null;
try {
  token = localStorage.getItem(TOKEN_KEY);
} catch {
  token = null;
}

let onUnauthorized: (() => void) | null = null;
export const setUnauthorizedHandler = (fn: (() => void) | null) => {
  onUnauthorized = fn;
};

export const tokenStore = {
  get: () => token,
  set: (t: string | null) => {
    token = t;
    try {
      if (t) localStorage.setItem(TOKEN_KEY, t);
      else localStorage.removeItem(TOKEN_KEY);
    } catch {
      /* storage unavailable: token lives in memory only */
    }
  },
};

interface Opts {
  method?: string;
  json?: unknown;
  form?: FormData;
  signal?: AbortSignal;
}

export async function api<T = any>(path: string, opts: Opts = {}): Promise<T> {
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  let body: BodyInit | undefined;
  if (opts.json !== undefined) {
    headers['Content-Type'] = 'application/json';
    body = JSON.stringify(opts.json);
  } else if (opts.form) {
    body = opts.form;
  }
  let res: Response;
  try {
    res = await fetch(path, { method: opts.method || (body ? 'POST' : 'GET'), headers, body, signal: opts.signal });
  } catch (e) {
    if ((e as Error)?.name === 'AbortError') throw e;
    throw new ApiError(0, 'network');
  }
  let data: any = null;
  try {
    data = await res.json();
  } catch {
    data = null;
  }
  if (!res.ok) {
    const detail = data?.detail;
    const code =
      detail && typeof detail === 'object' && !Array.isArray(detail) && detail.error
        ? detail.error
        : res.status === 422
          ? 'validation'
          : res.status === 401
            ? 'unauthorized'
            : `http_${res.status}`;
    if (res.status === 401 && token) onUnauthorized?.();
    throw new ApiError(res.status, code, detail && typeof detail === 'object' && !Array.isArray(detail) ? detail : {});
  }
  return data as T;
}

/** Protected images (diagnosis photos, documents) need the Authorization header -> blob URL. */
export async function fetchBlobUrl(path: string): Promise<string> {
  const res = await fetch(path, { headers: token ? { Authorization: `Bearer ${token}` } : {} });
  if (!res.ok) throw new ApiError(res.status, `http_${res.status}`);
  return URL.createObjectURL(await res.blob());
}
