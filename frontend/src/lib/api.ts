import { createClient } from "./supabase";
import type { Lead, Stats, UserPreferences } from "./types";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function authFetch(path: string, init: RequestInit = {}) {
  const supabase = createClient();
  const {
    data: { session },
  } = await supabase.auth.getSession();

  const token = session?.access_token;
  const res = await fetch(`${API}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init.headers || {}),
    },
  });

  if (!res.ok) {
    const err = await res.text();
    throw new Error(err || res.statusText);
  }
  return res.json();
}

export const api = {
  leads: {
    list: (params: Record<string, string | number | boolean> = {}): Promise<{ leads: Lead[] }> => {
      const qs = new URLSearchParams(
        Object.entries(params).map(([k, v]) => [k, String(v)])
      ).toString();
      return authFetch(`/api/leads${qs ? `?${qs}` : ""}`);
    },
    get: (id: string): Promise<Lead> => authFetch(`/api/leads/${id}`),
    feedback: (
      id: string,
      payload: { feedback?: "up" | "down" | null; contacted?: boolean; notes?: string }
    ) =>
      authFetch(`/api/leads/${id}/feedback`, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
  },

  stats: {
    get: (): Promise<Stats> => authFetch("/api/stats"),
  },

  users: {
    me: (): Promise<UserPreferences & { id: string; email: string }> =>
      authFetch("/api/users/me"),
    updatePreferences: (prefs: Partial<UserPreferences>) =>
      authFetch("/api/users/me/preferences", {
        method: "PUT",
        body: JSON.stringify(prefs),
      }),
  },

  ingestion: {
    run: () => authFetch("/api/ingestion/run", { method: "POST" }),
  },
};
