"use client";

import { useState } from "react";
import { createClient } from "@/lib/supabase";
import { useRouter } from "next/navigation";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const router = useRouter();
  const supabase = createClient();

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    const { error } = await supabase.auth.signInWithOtp({
      email,
      options: { emailRedirectTo: `${window.location.origin}/dashboard` },
    });
    setLoading(false);
    if (error) setError(error.message);
    else setSent(true);
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-zinc-50 px-4">
      <div className="w-full max-w-sm">
        <div className="text-center mb-8">
          <div className="text-3xl font-bold tracking-tight mb-1">AI Lead Collector</div>
          <p className="text-zinc-500 text-sm">
            Curated freelance dev leads from Hacker News, scored daily for you.
          </p>
        </div>

        {sent ? (
          <div className="card text-center">
            <div className="text-2xl mb-2">📧</div>
            <p className="font-semibold mb-1">Check your email</p>
            <p className="text-sm text-zinc-500">We sent a magic link to {email}</p>
          </div>
        ) : (
          <form onSubmit={handleLogin} className="card space-y-4">
            <div>
              <label className="block text-sm font-medium text-zinc-700 mb-1">
                Email address
              </label>
              <input
                type="email"
                required
                className="input"
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
            {error && <p className="text-sm text-red-600">{error}</p>}
            <button type="submit" disabled={loading} className="btn-primary w-full justify-center">
              {loading ? "Sending…" : "Send magic link"}
            </button>
            <p className="text-xs text-center text-zinc-400">
              No password needed. We'll email you a login link.
            </p>
          </form>
        )}
      </div>
    </div>
  );
}
