// frontend/src/lib/api.ts
// Handles typed API requests, CSRF double-submit tokens, and cookie sessions.

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');

let csrfTokenCache: string | null = null;

/**
 * Result of the last CSRF probe. `null` until the first probe completes.
 * The backend reports whether a valid session cookie is present, letting the
 * app skip the unauthenticated `/auth/me` probe (a 401 the browser would log
 * in the console on every logged-out visit).
 */
let sessionKnown: boolean | null = null;

export function hasSession(): boolean | null {
  return sessionKnown;
}

function resolveUrl(endpoint: string): string {
  if (endpoint.startsWith('http://') || endpoint.startsWith('https://')) {
    return endpoint;
  }
  return `${API_BASE_URL}${endpoint}`;
}

export async function fetchCsrfToken(): Promise<string> {
  if (csrfTokenCache) return csrfTokenCache;
  try {
    const res = await fetch(resolveUrl('/api/v1/auth/csrf'), { credentials: 'include' });
    if (res.ok) {
      const data = await res.json();
      csrfTokenCache = data.csrf_token;
      sessionKnown = typeof data.authenticated === 'boolean' ? data.authenticated : null;
      return data.csrf_token;
    }
  } catch (e) {
    console.error('Failed to fetch CSRF token:', e);
  }
  return '';
}

export function getCsrfFromCookie(): string {
  const match = document.cookie.match(/hcn_csrf=([^;]+)/);
  if (match) {
    return decodeURIComponent(match[1]);
  }
  return csrfTokenCache || '';
}

export async function apiRequest<T = any>(
  endpoint: string,
  options: RequestInit = {}
): Promise<{ data?: T; error?: string; status: number }> {
  const headers = new Headers(options.headers || {});
  
  if (!headers.has('Content-Type') && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
  }

  // Include CSRF token on mutating requests
  const method = (options.method || 'GET').toUpperCase();
  if (['POST', 'PUT', 'DELETE', 'PATCH'].includes(method)) {
    let csrf = getCsrfFromCookie();
    if (!csrf) {
      csrf = await fetchCsrfToken();
    }
    if (csrf) {
      headers.set('X-CSRF-Token', csrf);
    }
  }

  const url = resolveUrl(endpoint);

  try {
    const res = await fetch(url, {
      ...options,
      headers,
      credentials: 'include',
    });

    const status = res.status;
    let data: any = null;
    const contentType = res.headers.get('content-type') || '';
    if (contentType.includes('application/json')) {
      data = await res.json();
    } else {
      data = await res.text();
    }

    if (!res.ok) {
      const errorMsg = data?.detail || data?.message || `Request failed with status ${status}`;
      return { error: typeof errorMsg === 'string' ? errorMsg : JSON.stringify(errorMsg), status };
    }

    return { data, status };
  } catch (err: any) {
    const message = err?.message || 'Network error connecting to API';
    return {
      error: `${message} (Backend endpoint: ${url})`,
      status: 0,
    };
  }
}
