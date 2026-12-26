const API_BASE = import.meta.env.DEV ? "http://127.0.0.1:8000" : "";
const SESSION_STORAGE_KEY = "dataledger-session-token";
export const AUTH_LOCKED_EVENT = "dataledger:auth-locked";

export interface AuthStatus {
  auth_enabled: boolean;
  configured: boolean;
  unlocked: boolean;
  session_timeout_minutes: number;
}

export interface AuthSetupResponse {
  configured: boolean;
  unlocked: boolean;
  token: string;
  session_timeout_minutes: number;
  generated_key?: string;
}

let inMemoryToken: string | null = null;
let interceptorInstalled = false;

export function getSessionToken(): string | null {
  if (inMemoryToken) return inMemoryToken;
  if (typeof window !== "undefined") {
    try {
      const saved = window.sessionStorage.getItem(SESSION_STORAGE_KEY);
      if (saved) {
        inMemoryToken = saved;
        return saved;
      }
    } catch {
      return null;
    }
  }
  return null;
}

export function setSessionToken(token: string | null): void {
  inMemoryToken = token;
  if (typeof window !== "undefined") {
    try {
      if (token) {
        window.sessionStorage.setItem(SESSION_STORAGE_KEY, token);
      } else {
        window.sessionStorage.removeItem(SESSION_STORAGE_KEY);
      }
    } catch {
      // sessionStorage no disponible
    }
  }
}

export function installAuthFetchInterceptor(): void {
  if (interceptorInstalled || typeof window === "undefined") return;
  interceptorInstalled = true;
  const originalFetch = window.fetch.bind(window);

  window.fetch = async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    const urlStr = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
    const isApiCall = urlStr.includes("/api/v1/");
    const isAuthCall = urlStr.includes("/api/v1/auth/");

    let nextInit = init;
    if (isApiCall) {
      const headers = new Headers(init?.headers ?? (input instanceof Request ? input.headers : undefined));
      const token = getSessionToken();
      if (token && !headers.has("Authorization")) {
        headers.set("Authorization", `Bearer ${token}`);
      }
      nextInit = {
        ...init,
        headers,
        credentials: init?.credentials ?? "include",
      };
    }

    const response = await originalFetch(input, nextInit);
    if (isApiCall && !isAuthCall && response.status === 401) {
      setSessionToken(null);
      window.dispatchEvent(new CustomEvent(AUTH_LOCKED_EVENT));
    }
    return response;
  };
}

export async function getAuthStatus(): Promise<AuthStatus> {
  const res = await fetch(`${API_BASE}/api/v1/auth/status`, { credentials: "include" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as AuthStatus;
}

export async function setupLocalAuth(payload: {
  mode: "password" | "generated_key";
  password?: string;
  session_timeout_minutes?: number;
}): Promise<AuthSetupResponse> {
  const res = await fetch(`${API_BASE}/api/v1/auth/setup`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const body = (await res.json().catch(() => ({}))) as { detail?: string };
    throw new Error(body.detail ?? `HTTP ${res.status}`);
  }
  const data = (await res.json()) as AuthSetupResponse;
  setSessionToken(data.token);
  return data;
}

export async function unlockLocalAuth(secret: string): Promise<AuthSetupResponse> {
  const res = await fetch(`${API_BASE}/api/v1/auth/unlock`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ secret }),
  });
  if (!res.ok) {
    const body = (await res.json().catch(() => ({}))) as { detail?: string };
    throw new Error(body.detail ?? `HTTP ${res.status}`);
  }
  const data = (await res.json()) as AuthSetupResponse;
  setSessionToken(data.token);
  return data;
}

export async function lockLocalAuth(): Promise<void> {
  try {
    await fetch(`${API_BASE}/api/v1/auth/lock`, {
      method: "POST",
      credentials: "include",
    });
  } finally {
    setSessionToken(null);
  }
}
