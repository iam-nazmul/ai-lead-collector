"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { UserPreferences } from "@/lib/types";
import { Save, Loader2 } from "lucide-react";

const COMMON_STACK = [
  "Python", "TypeScript", "JavaScript", "React", "Next.js", "Node.js",
  "Go", "Rust", "PostgreSQL", "FastAPI", "Django", "Rails",
];

export default function SettingsPage() {
  const [prefs, setPrefs] = useState<UserPreferences | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [customStack, setCustomStack] = useState("");

  useEffect(() => {
    api.users.me().then((data) => {
      setPrefs({
        preferred_stack: data.preferred_stack || [],
        preferred_types: data.preferred_types || ["contract", "project"],
        min_budget: data.min_budget,
        max_budget: data.max_budget,
        remote_only: data.remote_only ?? true,
        timezone: data.timezone || "UTC",
        digest_time: data.digest_time || "07:00",
        digest_enabled: data.digest_enabled ?? true,
      });
    }).catch((e) => setError(e.message)).finally(() => setLoading(false));
  }, []);

  async function save() {
    if (!prefs) return;
    setSaving(true);
    try {
      await api.users.updatePreferences(prefs);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } finally {
      setSaving(false);
    }
  }

  function toggleStack(tag: string) {
    setPrefs((p) => {
      if (!p) return p;
      const has = p.preferred_stack.includes(tag);
      return {
        ...p,
        preferred_stack: has
          ? p.preferred_stack.filter((t) => t !== tag)
          : [...p.preferred_stack, tag],
      };
    });
  }

  function addCustomStack() {
    const tag = customStack.trim();
    if (!tag || !prefs) return;
    if (!prefs.preferred_stack.includes(tag)) {
      setPrefs({ ...prefs, preferred_stack: [...prefs.preferred_stack, tag] });
    }
    setCustomStack("");
  }

  function toggleType(type: string) {
    setPrefs((p) => {
      if (!p) return p;
      const has = p.preferred_types.includes(type);
      return {
        ...p,
        preferred_types: has
          ? p.preferred_types.filter((t) => t !== type)
          : [...p.preferred_types, type],
      };
    });
  }

  if (loading) {
    return (
      <div className="max-w-lg space-y-4">
        <div className="h-7 w-32 bg-zinc-200 rounded animate-pulse" />
        <div className="card h-64 animate-pulse bg-zinc-100" />
      </div>
    );
  }

  if (error || !prefs) {
    return (
      <div className="max-w-lg">
        <h1 className="text-2xl font-bold mb-4">Settings</h1>
        <div className="card text-sm text-red-600 bg-red-50 border border-red-200">
          {error || "Failed to load preferences."}
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-lg space-y-8">
      <div>
        <h1 className="text-2xl font-bold">Settings</h1>
        <p className="text-sm text-zinc-500 mt-0.5">Configure your preferences to improve lead scoring</p>
      </div>

      {/* Stack preferences */}
      <section className="card space-y-4">
        <h2 className="font-semibold">Preferred stack</h2>
        <p className="text-sm text-zinc-500">
          Leads matching these technologies will score higher.
        </p>
        <div className="flex flex-wrap gap-2">
          {COMMON_STACK.map((tag) => (
            <button
              key={tag}
              onClick={() => toggleStack(tag)}
              className={`badge text-sm px-3 py-1 cursor-pointer transition ${
                prefs.preferred_stack.includes(tag)
                  ? "bg-blue-600 text-white"
                  : "bg-zinc-100 text-zinc-600 hover:bg-zinc-200"
              }`}
            >
              {tag}
            </button>
          ))}
        </div>
        {/* Custom stack */}
        <div className="flex gap-2">
          <input
            type="text"
            className="input flex-1"
            placeholder="Add technology…"
            value={customStack}
            onChange={(e) => setCustomStack(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && addCustomStack()}
          />
          <button onClick={addCustomStack} className="btn-secondary">Add</button>
        </div>
        {prefs.preferred_stack.some((t) => !COMMON_STACK.includes(t)) && (
          <div className="flex flex-wrap gap-2">
            {prefs.preferred_stack
              .filter((t) => !COMMON_STACK.includes(t))
              .map((tag) => (
                <button
                  key={tag}
                  onClick={() => toggleStack(tag)}
                  className="badge bg-blue-600 text-white text-sm px-3 py-1 cursor-pointer"
                >
                  {tag} ×
                </button>
              ))}
          </div>
        )}
      </section>

      {/* Lead types */}
      <section className="card space-y-4">
        <h2 className="font-semibold">Lead types</h2>
        <div className="flex flex-wrap gap-2">
          {["contract", "project", "full-time", "equity"].map((type) => (
            <button
              key={type}
              onClick={() => toggleType(type)}
              className={`badge text-sm px-3 py-1 cursor-pointer transition ${
                prefs.preferred_types.includes(type)
                  ? "bg-zinc-900 text-white"
                  : "bg-zinc-100 text-zinc-600 hover:bg-zinc-200"
              }`}
            >
              {type}
            </button>
          ))}
        </div>
      </section>

      {/* Budget + remote */}
      <section className="card space-y-4">
        <h2 className="font-semibold">Budget & location</h2>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-zinc-600 mb-1">Min budget ($/mo)</label>
            <input
              type="number"
              className="input"
              placeholder="e.g. 3000"
              value={prefs.min_budget ?? ""}
              onChange={(e) =>
                setPrefs({ ...prefs, min_budget: e.target.value ? Number(e.target.value) : null })
              }
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-zinc-600 mb-1">Max budget ($/mo)</label>
            <input
              type="number"
              className="input"
              placeholder="e.g. 12000"
              value={prefs.max_budget ?? ""}
              onChange={(e) =>
                setPrefs({ ...prefs, max_budget: e.target.value ? Number(e.target.value) : null })
              }
            />
          </div>
        </div>
        <label className="flex items-center gap-3 cursor-pointer">
          <input
            type="checkbox"
            checked={prefs.remote_only}
            onChange={(e) => setPrefs({ ...prefs, remote_only: e.target.checked })}
            className="rounded"
          />
          <span className="text-sm">Remote only</span>
        </label>
      </section>

      {/* Digest settings */}
      <section className="card space-y-4">
        <h2 className="font-semibold">Email digest</h2>
        <label className="flex items-center gap-3 cursor-pointer">
          <input
            type="checkbox"
            checked={prefs.digest_enabled}
            onChange={(e) => setPrefs({ ...prefs, digest_enabled: e.target.checked })}
            className="rounded"
          />
          <span className="text-sm">Enable daily digest email</span>
        </label>
        <div>
          <label className="block text-xs font-medium text-zinc-600 mb-1">Timezone</label>
          <input
            type="text"
            className="input"
            placeholder="UTC"
            value={prefs.timezone}
            onChange={(e) => setPrefs({ ...prefs, timezone: e.target.value })}
          />
        </div>
      </section>

      <button onClick={save} disabled={saving} className="btn-primary">
        {saving ? <Loader2 size={14} className="animate-spin" /> : <Save size={14} />}
        {saved ? "Saved!" : "Save preferences"}
      </button>
    </div>
  );
}
