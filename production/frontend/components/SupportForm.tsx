"use client";
import { useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function SupportForm() {
  const [form, setForm] = useState({ name: "", email: "", subject: "", message: "" });
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<{ ticket_id: string; response: string; status: string } | null>(null);
  const [error, setError] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true); setError(""); setResult(null);
    try {
      const res = await fetch(`${API}/support/submit`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });
      if (!res.ok) { setError("Submission failed. Please try again."); return; }
      const data = await res.json();
      setResult(data);
      setForm({ name: "", email: "", subject: "", message: "" });
    } catch {
      setError("Could not connect to server. Please try again.");
    } finally { setLoading(false); }
  };

  const inp = "w-full bg-[#0d0d0d] border border-[#222] text-white px-3 sm:px-4 py-2.5 sm:py-3 rounded-lg text-sm focus:outline-none focus:border-[#FF6B00] focus:shadow-[0_0_0_2px_rgba(255,107,0,0.15)] transition-all placeholder-[#444]";

  return (
    <div className="relative w-full">
      {result ? (
        <div className="glass rounded-2xl p-5 sm:p-8 border border-[rgba(255,107,0,0.3)] glow-orange-sm animate-[fade-up_0.5s_ease-out]">
          <div className="flex flex-col xs:flex-row xs:items-center gap-3 mb-4">
            <div className="w-10 h-10 rounded-full flex items-center justify-center shrink-0"
              style={{ background: "rgba(255,107,0,0.15)" }}>
              <svg width="20" height="20" fill="none" viewBox="0 0 24 24">
                <path stroke="#FF6B00" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7"/>
              </svg>
            </div>
            <div className="flex-1 min-w-0">
              <p className="font-semibold text-white text-sm sm:text-base">Ticket Created</p>
              <p className="text-xs font-mono text-[#FF6B00] truncate">#{result.ticket_id?.slice(0,8)?.toUpperCase()}</p>
            </div>
            <span className={`text-xs px-3 py-1 rounded-full font-medium shrink-0 ${result.status === "escalated" ? "badge-escalated" : "badge-resolved"}`}>
              {result.status === "escalated" ? "Escalated" : "Resolved"}
            </span>
          </div>
          <p className="text-[#bbb] text-sm leading-relaxed border-t border-[#222] pt-4">{result.response}</p>
          <button onClick={() => setResult(null)}
            className="mt-5 text-sm text-[#FF6B00] hover:text-[#FF8C42] transition-colors">
            ← Submit another request
          </button>
        </div>
      ) : (
        <form onSubmit={submit} className="glass rounded-2xl p-5 sm:p-8 space-y-4 sm:space-y-5">
          <div className="grid grid-cols-1 xs:grid-cols-2 gap-4 sm:gap-5">
            <div>
              <label className="block text-xs font-medium text-[#666] mb-1.5 uppercase tracking-wider">Full Name</label>
              <input className={inp} placeholder="Your name" value={form.name}
                onChange={e => setForm(f => ({...f, name: e.target.value}))} required />
            </div>
            <div>
              <label className="block text-xs font-medium text-[#666] mb-1.5 uppercase tracking-wider">Email</label>
              <input type="email" className={inp} placeholder="you@example.com" value={form.email}
                onChange={e => setForm(f => ({...f, email: e.target.value}))} required />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-[#666] mb-1.5 uppercase tracking-wider">Subject</label>
            <input className={inp} placeholder="Brief description of your issue" value={form.subject}
              onChange={e => setForm(f => ({...f, subject: e.target.value}))} required />
          </div>
          <div>
            <label className="block text-xs font-medium text-[#666] mb-1.5 uppercase tracking-wider">Message</label>
            <textarea rows={4} className={inp + " resize-none"}
              placeholder="Describe your issue in detail (minimum 10 characters)"
              value={form.message}
              onChange={e => setForm(f => ({...f, message: e.target.value}))}
              required minLength={10} />
          </div>
          {error && <p className="text-red-400 text-xs sm:text-sm">{error}</p>}
          <button type="submit" disabled={loading}
            className="btn-primary w-full py-3 sm:py-4 text-sm font-semibold tracking-wide disabled:opacity-60 disabled:cursor-not-allowed">
            <span className="relative z-10 flex items-center justify-center gap-2">
              {loading ? (
                <>
                  <svg className="animate-spin w-4 h-4 shrink-0" viewBox="0 0 24 24" fill="none">
                    <circle cx="12" cy="12" r="10" stroke="rgba(255,255,255,0.3)" strokeWidth="3"/>
                    <path d="M12 2a10 10 0 0 1 10 10" stroke="white" strokeWidth="3" strokeLinecap="round"/>
                  </svg>
                  Processing...
                </>
              ) : "Send Support Request →"}
            </span>
          </button>
        </form>
      )}
    </div>
  );
}
