"use client";
import { useState } from "react";
import dynamic from "next/dynamic";
import SupportForm from "@/components/SupportForm";

const Robot = dynamic(() => import("@/components/Robot"), { ssr: false });

const NAV_LINKS = ["Features", "Channels", "Support", "Dashboard"];

const STATS = [
  { value: "99.9%", label: "Uptime SLA" },
  { value: "<30s",  label: "Response Time" },
  { value: "3",     label: "Channels" },
  { value: "24/7",  label: "Always Active" },
];

const CHANNELS = [
  {
    icon: (
      <svg width="26" height="26" viewBox="0 0 24 24" fill="none">
        <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" stroke="#FF6B00" strokeWidth="2"/>
        <polyline points="22,6 12,13 2,6" stroke="#FF6B00" strokeWidth="2"/>
      </svg>
    ),
    name: "Gmail",
    desc: "Pub/Sub push notifications trigger instant AI processing. Replies sent in thread with professional formatting.",
    tag: "ACTIVE",
  },
  {
    icon: (
      <svg width="26" height="26" viewBox="0 0 24 24" fill="none">
        <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" stroke="#FF6B00" strokeWidth="2" strokeLinejoin="round"/>
        <circle cx="9" cy="10" r="1" fill="#FF6B00"/>
        <circle cx="12" cy="10" r="1" fill="#FF6B00"/>
        <circle cx="15" cy="10" r="1" fill="#FF6B00"/>
      </svg>
    ),
    name: "WhatsApp",
    desc: "Twilio webhook with smart burst merging — multiple rapid messages combined into a single AI response.",
    tag: "ACTIVE",
  },
  {
    icon: (
      <svg width="26" height="26" viewBox="0 0 24 24" fill="none">
        <rect x="2" y="3" width="20" height="18" rx="3" stroke="#FF6B00" strokeWidth="2"/>
        <path d="M8 10h8M8 14h5" stroke="#FF6B00" strokeWidth="2" strokeLinecap="round"/>
      </svg>
    ),
    name: "Web Form",
    desc: "Embedded support form with real-time AI response. Ticket created, processed, and answered in under 30s.",
    tag: "ACTIVE",
  },
];

const FEATURES = [
  { title: "Semantic Search",   desc: "BGE embeddings + pgvector for accurate knowledge retrieval across product docs.",           icon: "🔍" },
  { title: "Smart Escalation",  desc: "Deterministic pre-checks detect pricing, refund, and human-request patterns before LLM.",   icon: "⚡" },
  { title: "Unified CRM",       desc: "Customers identified across channels. Full conversation history, tickets, and metrics.",     icon: "🗂️" },
  { title: "Channel Adaptation",desc: "Responses auto-formatted for email formality, WhatsApp brevity, or web form richness.",     icon: "🎯" },
  { title: "Sentiment Analysis",desc: "Real-time frustration detection. Negative signals auto-escalate to human agents.",          icon: "📊" },
  { title: "Daily Reports",     desc: "Automated analytics: escalation rates, P95 response times, trending topics per channel.",   icon: "📈" },
];

export default function Home() {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <div className="min-h-screen bg-[#0a0a0a] text-white grid-bg overflow-x-hidden">

      {/* ── NAV ── */}
      <nav className="fixed top-0 left-0 right-0 z-50 flex items-center justify-between px-4 sm:px-6 md:px-10 lg:px-16 py-3 sm:py-4"
        style={{ background: "rgba(10,10,10,0.90)", backdropFilter: "blur(20px)", borderBottom: "1px solid rgba(255,107,0,0.08)" }}>

        {/* Logo */}
        <a href="/" className="flex items-center gap-2 shrink-0">
          <div className="w-7 h-7 sm:w-8 sm:h-8 rounded-lg flex items-center justify-center shrink-0"
            style={{ background: "linear-gradient(135deg,#FF6B00,#FF4500)" }}>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="white">
              <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/>
            </svg>
          </div>
          <span className="font-display text-lg sm:text-xl tracking-wider text-white">FLOWFORGE</span>
        </a>

        {/* Desktop links */}
        <div className="hidden md:flex items-center gap-6 lg:gap-8">
          {NAV_LINKS.map(l => (
            <a key={l}
              href={l === "Dashboard" ? "/dashboard" : `#${l.toLowerCase()}`}
              className="text-sm text-[#777] hover:text-[#FF6B00] transition-colors font-medium">
              {l}
            </a>
          ))}
        </div>

        <a href="#support" className="hidden md:block btn-primary px-4 lg:px-5 py-2 text-sm">
          <span className="relative z-10">Get Support</span>
        </a>

        {/* Mobile hamburger */}
        <button className="md:hidden p-1 text-[#888] hover:text-white transition-colors"
          onClick={() => setMenuOpen(!menuOpen)} aria-label="Toggle menu">
          <svg width="22" height="22" fill="none" stroke="currentColor" strokeWidth="2">
            {menuOpen
              ? <><path d="M18 6L6 18"/><path d="M6 6l12 12"/></>
              : <><path d="M3 12h18"/><path d="M3 6h18"/><path d="M3 18h18"/></>}
          </svg>
        </button>
      </nav>

      {/* Mobile menu overlay */}
      {menuOpen && (
        <div className="fixed inset-0 z-40 flex flex-col pt-[60px]"
          style={{ background: "rgba(10,10,10,0.98)" }}>
          <div className="flex flex-col items-center justify-center flex-1 gap-7">
            {NAV_LINKS.map(l => (
              <a key={l}
                href={l === "Dashboard" ? "/dashboard" : `#${l.toLowerCase()}`}
                className="font-display text-3xl text-white hover:text-[#FF6B00] transition-colors tracking-wide"
                onClick={() => setMenuOpen(false)}>
                {l}
              </a>
            ))}
            <a href="#support"
              className="btn-primary mt-2 px-10 py-3 text-base font-semibold"
              onClick={() => setMenuOpen(false)}>
              <span className="relative z-10">Get Support</span>
            </a>
          </div>
        </div>
      )}

      {/* ── HERO ── */}
      <section className="relative pt-[60px] sm:pt-[68px] min-h-screen flex items-center">
        {/* Decorative orb */}
        <div className="absolute top-1/3 right-1/3 w-[500px] h-[500px] rounded-full pointer-events-none opacity-30"
          style={{ background: "radial-gradient(circle, rgba(255,107,0,0.07) 0%, transparent 65%)" }} />

        <div className="w-full max-w-7xl mx-auto px-4 sm:px-6 md:px-10 lg:px-16 py-12 sm:py-16 lg:py-20">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-10 lg:gap-8 items-center">

            {/* ── LEFT: Copy ── */}
            <div className="space-y-6 sm:space-y-8 text-center lg:text-left animate-[fade-up_0.7s_ease-out]">

              {/* Badge */}
              <div className="inline-flex items-center gap-2 px-3 sm:px-4 py-1.5 sm:py-2 rounded-full text-[10px] sm:text-xs font-mono font-medium max-w-full"
                style={{ background: "rgba(255,107,0,0.1)", border: "1px solid rgba(255,107,0,0.25)", color: "#FF8C42" }}>
                <span className="w-1.5 h-1.5 rounded-full bg-[#FF6B00] animate-pulse inline-block shrink-0" />
                <span className="sm:hidden">ONLINE · 3 CHANNELS ACTIVE</span>
                <span className="hidden sm:inline">SYSTEM ONLINE · ALL 3 CHANNELS ACTIVE</span>
              </div>

              {/* Headline */}
              <h1 className="font-display leading-[0.9] text-white"
                style={{ fontSize: "clamp(2.6rem, 8vw, 5.5rem)" }}>
                AI THAT
                <br />
                <span className="gradient-text text-glow">NEVER</span>
                <br />
                SLEEPS.
              </h1>

              {/* Sub */}
              <p className="text-[#777] text-base sm:text-lg leading-relaxed max-w-sm sm:max-w-md mx-auto lg:mx-0 font-light">
                Support that never stops. FlowForge&apos;s AI handles Gmail, WhatsApp, and Web — 24/7 — escalating only what needs a human.
              </p>

              {/* CTAs */}
              <div className="flex flex-col xs:flex-row gap-3 justify-center lg:justify-start">
                <a href="#support"
                  className="btn-primary px-6 sm:px-8 py-3 sm:py-4 text-sm sm:text-base font-semibold text-center">
                  <span className="relative z-10">Submit a Request →</span>
                </a>
                <a href="/dashboard"
                  className="px-6 sm:px-8 py-3 sm:py-4 text-sm sm:text-base font-semibold text-center rounded text-[#FF6B00] border border-[rgba(255,107,0,0.3)] hover:border-[#FF6B00] hover:bg-[rgba(255,107,0,0.05)] transition-all">
                  View Dashboard
                </a>
              </div>

              {/* Stats */}
              <div className="flex flex-wrap justify-center lg:justify-start gap-5 sm:gap-8 pt-2">
                {STATS.map(s => (
                  <div key={s.label} className="text-center lg:text-left">
                    <p className="font-display text-2xl sm:text-3xl text-[#FF6B00]">{s.value}</p>
                    <p className="text-[10px] sm:text-xs text-[#444] mt-0.5 uppercase tracking-wider">{s.label}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* ── RIGHT: Robot ── */}
            <div className="flex items-center justify-center animate-[fade-up_0.7s_ease-out_0.2s_both]">
              {/* Robot scales fluidly from small mobile up to desktop */}
              <div className="relative"
                style={{ width: "min(280px, 72vw)", height: "min(370px, 95vw)" }}>
                <Robot />
              </div>
            </div>

          </div>
        </div>

        {/* Scroll cue */}
        <div className="absolute bottom-6 left-1/2 -translate-x-1/2 flex flex-col items-center gap-1.5 animate-bounce opacity-30 pointer-events-none">
          <span className="text-[10px] text-[#555] uppercase tracking-widest">Scroll</span>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#555" strokeWidth="2">
            <path d="M12 5v14M5 12l7 7 7-7"/>
          </svg>
        </div>
      </section>

      {/* ── CHANNELS ── */}
      <section id="channels" className="py-16 sm:py-20 md:py-24 relative">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 md:px-10 lg:px-16">

          <div className="text-center mb-10 sm:mb-14">
            <p className="font-mono text-[#FF6B00] text-xs sm:text-sm uppercase tracking-widest mb-3">Multi-Channel</p>
            <h2 className="font-display text-white" style={{ fontSize: "clamp(2rem, 6vw, 3.75rem)" }}>
              HOW IT WORKS
            </h2>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 sm:gap-5 lg:gap-6">
            {CHANNELS.map((c, i) => (
              <div key={c.name}
                className="glass rounded-2xl p-5 sm:p-6 lg:p-8 group cursor-default relative overflow-hidden"
                style={{ animationDelay: `${i * 0.15}s` }}>
                <div className="absolute top-0 left-0 right-0 h-px opacity-0 group-hover:opacity-100 transition-opacity"
                  style={{ background: "linear-gradient(90deg, transparent, #FF6B00, transparent)" }} />

                <div className="w-12 h-12 sm:w-14 sm:h-14 rounded-xl flex items-center justify-center mb-5"
                  style={{ background: "rgba(255,107,0,0.1)", border: "1px solid rgba(255,107,0,0.2)" }}>
                  {c.icon}
                </div>

                <div className="flex items-center justify-between mb-3">
                  <h3 className="font-display text-xl sm:text-2xl text-white">{c.name}</h3>
                  <span className="text-xs font-mono px-2 py-0.5 rounded badge-resolved">{c.tag}</span>
                </div>

                <p className="text-[#555] text-sm leading-relaxed">{c.desc}</p>

                <div className="mt-5 flex items-center gap-2 text-[#FF6B00] text-sm font-medium opacity-0 group-hover:opacity-100 transition-opacity">
                  <span>Active pipeline</span>
                  <svg width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M5 12h14M12 5l7 7-7 7"/>
                  </svg>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── FEATURES ── */}
      <section id="features" className="py-16 sm:py-20 md:py-24 relative"
        style={{ background: "linear-gradient(180deg, transparent 0%, rgba(255,107,0,0.02) 50%, transparent 100%)" }}>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 md:px-10 lg:px-16">

          <div className="text-center mb-10 sm:mb-14">
            <p className="font-mono text-[#FF6B00] text-xs sm:text-sm uppercase tracking-widest mb-3">Capabilities</p>
            <h2 className="font-display text-white" style={{ fontSize: "clamp(2rem, 6vw, 3.75rem)" }}>
              BUILT FOR SCALE
            </h2>
          </div>

          <div className="grid grid-cols-1 xs:grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-5">
            {FEATURES.map((f, i) => (
              <div key={f.title}
                className="glass rounded-xl p-5 sm:p-6 group hover:border-[rgba(255,107,0,0.3)] transition-all duration-300 cursor-default"
                style={{ animationDelay: `${i * 0.1}s` }}>
                <div className="text-2xl sm:text-3xl mb-3">{f.icon}</div>
                <h3 className="font-semibold text-white mb-2 text-sm sm:text-base">{f.title}</h3>
                <p className="text-[#555] text-xs sm:text-sm leading-relaxed">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── SUPPORT FORM ── */}
      <section id="support" className="py-16 sm:py-20 md:py-24">
        <div className="max-w-2xl mx-auto px-4 sm:px-6 md:px-10">
          <div className="text-center mb-8 sm:mb-12">
            <p className="font-mono text-[#FF6B00] text-xs sm:text-sm uppercase tracking-widest mb-3">Contact</p>
            <h2 className="font-display text-white mb-3" style={{ fontSize: "clamp(2rem, 6vw, 3.75rem)" }}>
              GET SUPPORT
            </h2>
            <p className="text-[#555] text-sm sm:text-base">AI answers in under 30 seconds. Complex issues escalated to specialists.</p>
          </div>
          <SupportForm />
        </div>
      </section>

      {/* ── FOOTER ── */}
      <footer className="border-t py-8 sm:py-12 px-4 sm:px-6 md:px-10 lg:px-16" style={{ borderColor: "#1a1a1a" }}>
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4 sm:gap-6 text-center sm:text-left">
          <a href="/" className="flex items-center gap-2">
            <div className="w-6 h-6 sm:w-7 sm:h-7 rounded flex items-center justify-center shrink-0"
              style={{ background: "linear-gradient(135deg,#FF6B00,#FF4500)" }}>
              <svg width="12" height="12" viewBox="0 0 24 24" fill="white">
                <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/>
              </svg>
            </div>
            <span className="font-display text-base sm:text-lg tracking-wider text-white">FLOWFORGE</span>
          </a>
          <p className="text-[#333] text-xs sm:text-sm order-last sm:order-none">
            AI Customer Success · All 3 channels active · 99.9% uptime
          </p>
          <div className="flex gap-5 sm:gap-6">
            <a href="/dashboard" className="text-sm text-[#444] hover:text-[#FF6B00] transition-colors">Dashboard</a>
            <a href="#support"   className="text-sm text-[#444] hover:text-[#FF6B00] transition-colors">Support</a>
          </div>
        </div>
      </footer>

    </div>
  );
}
