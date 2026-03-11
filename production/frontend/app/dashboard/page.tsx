"use client";
import { useState, useEffect, useCallback, useRef } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// ─── Types ───────────────────────────────────────────────────
interface Summary { total:number; resolved:number; escalated:number; open:number; pending:number; avg_response_time_s:number; }
interface ChannelMetric { total_conversations:number; avg_sentiment:number; escalations:number; escalation_rate:number; }
interface Metrics { email:ChannelMetric; whatsapp:ChannelMetric; web_form:ChannelMetric; }
interface Ticket {
  id:string; source_channel:string; status:string; priority:string; category?:string;
  created_at:string; resolved_at?:string; resolution_notes?:string;
  customer_email?:string; customer_name?:string; customer_phone?:string;
  first_message?:string; agent_response?:string; response_time_ms?:number;
}
interface Message { id:string; direction:string; role:string; content:string; created_at:string; latency_ms?:number; channel:string; }
interface TicketDetail extends Ticket { messages: Message[]; }
interface Customer { id:string; email?:string; phone?:string; name?:string; conversations:number; tickets:number; created_at:string; }

// ─── Helpers ─────────────────────────────────────────────────
const CHANNEL_LABEL: Record<string,string> = { email:"Gmail", whatsapp:"WhatsApp", web_form:"Web Form" };
const STATUS_CLASS: Record<string,string> = {
  resolved: "badge-resolved", escalated: "badge-escalated",
  open: "badge-open", pending: "text-[#888] bg-[rgba(136,136,136,0.1)] border border-[#333]",
};
const PRIORITY_COLOR: Record<string,string> = { high:"#ef4444", medium:"#FF8C42", low:"#22c55e" };
const CH_ICON: Record<string,React.ReactNode> = {
  email: <svg width="14" height="14" viewBox="0 0 24 24" fill="none"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" stroke="#FF8C42" strokeWidth="2"/><polyline points="22,6 12,13 2,6" stroke="#FF8C42" strokeWidth="2"/></svg>,
  whatsapp: <svg width="14" height="14" viewBox="0 0 24 24" fill="none"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" stroke="#FF8C42" strokeWidth="2"/></svg>,
  web_form: <svg width="14" height="14" viewBox="0 0 24 24" fill="none"><rect x="2" y="3" width="20" height="18" rx="3" stroke="#FF8C42" strokeWidth="2"/><path d="M8 10h8M8 14h5" stroke="#FF8C42" strokeWidth="2" strokeLinecap="round"/></svg>,
};

function timeAgo(iso: string) {
  const diff = Date.now() - new Date(iso).getTime();
  const m = Math.floor(diff/60000);
  if (m < 1) return "just now";
  if (m < 60) return `${m}m ago`;
  if (m < 1440) return `${Math.floor(m/60)}h ago`;
  return `${Math.floor(m/1440)}d ago`;
}

function SentimentBar({ value }: { value:number }) {
  const pct = Math.min(Math.max((value+1)/2*100, 0), 100);
  const col = pct>65?"#22c55e":pct>40?"#FF8C42":"#ef4444";
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-1 rounded-full bg-[#1a1a1a]">
        <div className="h-full rounded-full transition-all duration-700" style={{width:`${pct}%`,background:col}}/>
      </div>
      <span className="text-xs font-mono w-10 text-right" style={{color:col}}>{value.toFixed(2)}</span>
    </div>
  );
}

// ─── Sidebar ─────────────────────────────────────────────────
const NAV = [
  { id:"overview",  icon:"◈", label:"Overview" },
  { id:"escalated", icon:"⚡", label:"Escalated Queue" },
  { id:"tickets",   icon:"⊟", label:"All Tickets" },
  { id:"channels",  icon:"⊡", label:"Channels" },
  { id:"customers", icon:"◉", label:"Customers" },
];

// ─── Main ─────────────────────────────────────────────────────
export default function Dashboard() {
  const [tab, setTab]           = useState("overview");
  const [sidebar, setSidebar]   = useState(false);
  const [summary, setSummary]   = useState<Summary|null>(null);
  const [metrics, setMetrics]   = useState<Metrics|null>(null);
  const [tickets, setTickets]   = useState<Ticket[]>([]);
  const [ticketTotal, setTicketTotal] = useState(0);
  const [ticketPage, setTicketPage]   = useState(1);
  const [statusFilter, setStatusFilter] = useState("");
  const [channelFilter, setChannelFilter] = useState("");
  const [detail, setDetail]     = useState<TicketDetail|null>(null);
  const [statusNote, setStatusNote] = useState("");
  const [statusLoading, setStatusLoading] = useState(false);
  const [toast, setToast] = useState<{msg:string;ok:boolean}|null>(null);
  const [loading, setLoading]   = useState(true);
  const [lastUp, setLastUp]     = useState<Date|null>(null);
  const [searchQ, setSearchQ]   = useState("");
  const [searchType, setSearchType] = useState<"email"|"phone">("email");
  const [customer, setCustomer] = useState<Customer|null>(null);
  const [searchErr, setSearchErr] = useState("");
  const [searchLoading, setSearchLoading] = useState(false);
  const [escalatedTickets, setEscalatedTickets] = useState<Ticket[]>([]);
  const ticketRefs = useRef<Record<string,boolean>>({});
  const LIMIT = 20;

  // ── Fetch all data ──
  const [apiDown, setApiDown] = useState(false);

  const fetchAll = useCallback(async () => {
    try {
      const [sumRes, metRes] = await Promise.all([
        fetch(`${API}/tickets/summary`),
        fetch(`${API}/metrics/channels`),
      ]);
      if (sumRes.ok) setSummary(await sumRes.json());
      if (metRes.ok) setMetrics(await metRes.json());
      setLastUp(new Date());
      setApiDown(false);
    } catch {
      setApiDown(true);
    } finally { setLoading(false); }
  }, []);

  const fetchTickets = useCallback(async (page=1, st="", ch="") => {
    const offset = (page-1)*LIMIT;
    const params = new URLSearchParams({ limit:String(LIMIT), offset:String(offset) });
    if (st) params.set("status", st);
    if (ch) params.set("channel", ch);
    const res = await fetch(`${API}/tickets?${params}`);
    if (res.ok) {
      const data = await res.json();
      setTickets(data.tickets);
      setTicketTotal(data.total);
    }
  }, []);

  const fetchEscalated = useCallback(async () => {
    try {
      const res = await fetch(`${API}/tickets?status=escalated&limit=50`);
      if (res.ok) {
        const data = await res.json();
        setEscalatedTickets(data.tickets);
      }
    } catch {
      // silently ignore — apiDown banner already covers connectivity issues
    }
  }, []);

  useEffect(() => { fetchAll(); const iv = setInterval(fetchAll, 30000); return ()=>clearInterval(iv); }, [fetchAll]);
  useEffect(() => { if (tab==="tickets") fetchTickets(ticketPage, statusFilter, channelFilter); }, [tab, ticketPage, statusFilter, channelFilter, fetchTickets]);
  // Poll escalated queue every 10s regardless of active tab
  useEffect(() => { fetchEscalated(); const iv = setInterval(fetchEscalated, 10000); return ()=>clearInterval(iv); }, [fetchEscalated]);
  // Also refresh ticket list every 15s when on that tab
  useEffect(() => {
    if (tab !== "tickets") return;
    const iv = setInterval(() => fetchTickets(ticketPage, statusFilter, channelFilter), 15000);
    return () => clearInterval(iv);
  }, [tab, ticketPage, statusFilter, channelFilter, fetchTickets]);

  const openDetail = async (id: string) => {
    ticketRefs.current[id] = true;
    const res = await fetch(`${API}/tickets/${id}/detail`);
    if (res.ok) setDetail(await res.json());
  };

  const updateTicketStatus = async (status: string) => {
    if (!detail) return;
    setStatusLoading(true);
    try {
      const res = await fetch(`${API}/tickets/${detail.id}/status`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status, resolution_notes: statusNote || null }),
      });
      if (!res.ok) throw new Error();
      setToast({ msg: `Ticket marked as ${status}`, ok: true });
      setStatusNote("");
      await openDetail(detail.id);
      fetchTickets(ticketPage, statusFilter, channelFilter);
      fetchEscalated();
      fetchAll();
    } catch {
      setToast({ msg: "Failed to update status", ok: false });
    } finally {
      setStatusLoading(false);
      setTimeout(() => setToast(null), 3000);
    }
  };

  const lookupCustomer = async () => {
    setSearchLoading(true); setSearchErr(""); setCustomer(null);
    try {
      const p = searchType==="email" ? `email=${encodeURIComponent(searchQ)}` : `phone=${encodeURIComponent(searchQ)}`;
      const res = await fetch(`${API}/customers/lookup?${p}`);
      if (res.status===404) { setSearchErr("Customer not found."); return; }
      if (!res.ok) { setSearchErr("Lookup failed."); return; }
      setCustomer(await res.json());
    } catch { setSearchErr("Could not connect."); }
    finally { setSearchLoading(false); }
  };

  const inp = "bg-[#0d0d0d] border border-[#222] text-white px-3 py-2 text-sm focus:outline-none focus:border-[#FF6B00] transition-all placeholder-[#444] rounded-lg";

  return (
    <div className="min-h-screen bg-[#0a0a0a] text-white flex flex-col">
      {apiDown && (
        <div className="bg-[rgba(239,68,68,0.12)] border-b border-[rgba(239,68,68,0.25)] px-4 py-2 text-center text-xs text-[#ef4444]">
          ⚠ Cannot reach API at <code className="font-mono">{API}</code> — make sure Docker is running: <code className="font-mono">docker compose up -d</code>
        </div>
      )}
      {/* ── Top bar ── */}
      <header className="flex items-center justify-between px-4 py-3 border-b border-[#1a1a1a] sticky top-0 z-30"
        style={{background:"rgba(10,10,10,0.97)",backdropFilter:"blur(16px)"}}>
        <div className="flex items-center gap-3">
          <button className="md:hidden text-[#666]" onClick={()=>setSidebar(!sidebar)}>
            <svg width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2"><path d="M3 12h18M3 6h18M3 18h18"/></svg>
          </button>
          <a href="/" className="flex items-center gap-2 shrink-0">
            <div className="w-7 h-7 rounded flex items-center justify-center shrink-0" style={{background:"linear-gradient(135deg,#FF6B00,#FF4500)"}}>
              <svg width="13" height="13" viewBox="0 0 24 24" fill="white"><path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/></svg>
            </div>
            <span className="font-display text-base tracking-wider hidden sm:block">FLOWFORGE</span>
          </a>
          <span className="text-[#333] hidden sm:block">·</span>
          <span className="text-sm text-[#444] font-mono hidden sm:block">Support Dashboard</span>
        </div>
        <div className="flex items-center gap-3">
          {lastUp && (
            <span className="hidden sm:flex items-center gap-1.5 text-xs text-[#333] font-mono">
              <span className="w-1.5 h-1.5 rounded-full bg-[#22c55e] animate-pulse inline-block"/>
              {lastUp.toLocaleTimeString()}
            </span>
          )}
          <button onClick={fetchAll} className="text-xs px-3 py-1.5 rounded-lg border border-[rgba(255,107,0,0.2)] text-[#FF6B00] hover:border-[#FF6B00] transition-all">
            ↻ Refresh
          </button>
        </div>
      </header>

      <div className="flex flex-1">
        {/* ── Sidebar ── */}
        {sidebar && <div className="fixed inset-0 z-10 bg-black/70 md:hidden" onClick={()=>setSidebar(false)}/>}
        <aside className={`fixed md:sticky top-0 md:top-[49px] h-full md:h-[calc(100vh-49px)] z-20 w-52 border-r border-[#1a1a1a] flex flex-col transition-transform duration-300 shrink-0 ${sidebar?"translate-x-0":"-translate-x-full md:translate-x-0"}`}
          style={{background:"#0d0d0d"}}>
          <nav className="flex-1 p-3 pt-5 space-y-1">
            {NAV.map(n=>(
              <button key={n.id} onClick={()=>{setTab(n.id);setSidebar(false);}}
                className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm font-medium transition-all text-left ${tab===n.id?"text-white bg-[rgba(255,107,0,0.12)] border border-[rgba(255,107,0,0.25)]":"text-[#555] hover:text-[#888] hover:bg-[#161616]"}`}>
                <span className={`text-sm ${tab===n.id?"text-[#FF6B00]":""}`}>{n.icon}</span>
                <span className="flex-1">{n.label}</span>
                {n.id==="escalated" && escalatedTickets.length>0 && (
                  <span className="text-xs font-bold px-1.5 py-0.5 rounded-full bg-[#FF4500] text-white min-w-[20px] text-center">
                    {escalatedTickets.length}
                  </span>
                )}
              </button>
            ))}
          </nav>
          {/* Quick stats in sidebar */}
          <div className="p-3 border-t border-[#1a1a1a] space-y-2">
            {summary && [
              {label:"Total", val:summary.total, col:"#FF6B00"},
              {label:"Open", val:summary.open, col:"#3b82f6"},
              {label:"Escalated", val:summary.escalated, col:"#FF4500"},
            ].map(s=>(
              <div key={s.label} className="flex justify-between items-center px-2">
                <span className="text-xs text-[#444]">{s.label}</span>
                <span className="text-xs font-mono font-bold" style={{color:s.col}}>{s.val}</span>
              </div>
            ))}
          </div>
          <div className="p-3 border-t border-[#1a1a1a]">
            <a href="/" className="flex items-center gap-2 text-xs text-[#444] hover:text-[#FF6B00] transition-colors px-2 py-1">
              <svg width="12" height="12" fill="none" stroke="currentColor" strokeWidth="2"><path d="M15 18l-6-6 6-6"/></svg>
              Back to site
            </a>
          </div>
        </aside>

        {/* ── Content ── */}
        <main className="flex-1 p-4 md:p-6 overflow-auto">

          {/* ══ OVERVIEW ══ */}
          {tab==="overview" && (
            <div className="space-y-6 animate-[fade-up_0.4s_ease-out]">
              <div>
                <h1 className="font-display text-2xl sm:text-3xl md:text-4xl">OVERVIEW</h1>
                <p className="text-[#444] text-sm mt-1">Live metrics · auto-refresh every 30s</p>
              </div>

              {/* 6 stat cards */}
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                {[
                  {label:"Total Tickets", val:summary?.total, col:"#FF6B00", icon:"🎫"},
                  {label:"Open",          val:summary?.open,  col:"#3b82f6", icon:"📂"},
                  {label:"Resolved",      val:summary?.resolved, col:"#22c55e", icon:"✓"},
                  {label:"Escalated",     val:summary?.escalated, col:"#FF4500", icon:"⚡"},
                  {label:"Pending",       val:summary?.pending,   col:"#a855f7", icon:"⏳"},
                  {label:"Avg Response",  val:summary?.avg_response_time_s ? `${summary.avg_response_time_s}s` : "—", col:"#FF8C42", icon:"⚡"},
                ].map(c=>(
                  <div key={c.label} className="glass rounded-xl p-4 group">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-lg">{c.icon}</span>
                      <div className="w-1.5 h-1.5 rounded-full animate-pulse" style={{background:c.col}}/>
                    </div>
                    <p className="font-display text-2xl md:text-3xl" style={{color:c.col}}>
                      {loading?"—":c.val??0}
                    </p>
                    <p className="text-xs text-[#444] mt-1 leading-tight">{c.label}</p>
                  </div>
                ))}
              </div>

              {/* Channel table */}
              <div className="glass rounded-2xl overflow-hidden">
                <div className="px-5 py-3 border-b border-[#1a1a1a] flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-[#888] uppercase tracking-wider">Channel Performance — Last 24h</h2>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b border-[#111]">
                        <th className="px-3 sm:px-5 py-3 text-left text-xs text-[#444] uppercase tracking-wider font-medium">Channel</th>
                        <th className="px-3 sm:px-5 py-3 text-left text-xs text-[#444] uppercase tracking-wider font-medium">Convos</th>
                        <th className="px-3 sm:px-5 py-3 text-left text-xs text-[#444] uppercase tracking-wider font-medium">Escalated</th>
                        <th className="px-3 sm:px-5 py-3 text-left text-xs text-[#444] uppercase tracking-wider font-medium">Rate</th>
                        <th className="px-3 sm:px-5 py-3 text-left text-xs text-[#444] uppercase tracking-wider font-medium hidden md:table-cell">Avg Sentiment</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(["email","whatsapp","web_form"] as const).map(ch=>{
                        const m = metrics?.[ch];
                        return (
                          <tr key={ch} className="border-b border-[#111] hover:bg-[rgba(255,107,0,0.02)] transition-colors">
                            <td className="px-3 sm:px-5 py-3">
                              <div className="flex items-center gap-2">
                                {CH_ICON[ch]}
                                <span className="text-sm font-medium">{CHANNEL_LABEL[ch]}</span>
                              </div>
                            </td>
                            <td className="px-3 sm:px-5 py-3 font-mono text-sm">{loading?"—":m?.total_conversations??0}</td>
                            <td className="px-3 sm:px-5 py-3 font-mono text-sm text-[#FF8C42]">{loading?"—":m?.escalations??0}</td>
                            <td className="px-3 sm:px-5 py-3">
                              <span className={`text-xs px-2 py-0.5 rounded font-mono ${(m?.escalation_rate??0)>20?"badge-escalated":"badge-resolved"}`}>
                                {m?.escalation_rate?.toFixed(1)??"0"}%
                              </span>
                            </td>
                            <td className="px-3 sm:px-5 py-3 min-w-[140px] hidden md:table-cell"><SentimentBar value={m?.avg_sentiment??0}/></td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Recent tickets preview */}
              <div className="glass rounded-2xl overflow-hidden">
                <div className="px-5 py-3 border-b border-[#1a1a1a] flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-[#888] uppercase tracking-wider">Recent Tickets</h2>
                  <button onClick={()=>setTab("tickets")} className="text-xs text-[#FF6B00] hover:text-[#FF8C42]">View all →</button>
                </div>
                <RecentTickets onOpen={openDetail}/>
              </div>
            </div>
          )}

          {/* ══ ESCALATED QUEUE ══ */}
          {tab==="escalated" && (
            <div className="space-y-5 animate-[fade-up_0.4s_ease-out]">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <h1 className="font-display text-2xl sm:text-3xl md:text-4xl">ESCALATED QUEUE</h1>
                  <p className="text-[#444] text-sm mt-1">
                    {escalatedTickets.length} ticket{escalatedTickets.length!==1?"s":""} awaiting human attention · auto-refreshes every 10s
                  </p>
                </div>
                <button onClick={fetchEscalated}
                  className="text-xs px-3 py-1.5 rounded-lg border border-[rgba(255,107,0,0.2)] text-[#FF6B00] hover:border-[#FF6B00] transition-all self-start sm:self-auto">
                  ↻ Refresh
                </button>
              </div>

              {escalatedTickets.length === 0 ? (
                <div className="glass rounded-2xl p-12 text-center">
                  <p className="text-4xl mb-4">✓</p>
                  <p className="text-[#555] text-sm">No escalated tickets — all clear</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {escalatedTickets.map(t=>(
                    <div key={t.id} onClick={()=>openDetail(t.id)}
                      className="glass rounded-xl p-4 sm:p-5 cursor-pointer hover:border-[rgba(255,69,0,0.4)] transition-all group border border-[rgba(255,69,0,0.2)]">
                      <div className="flex flex-col sm:flex-row sm:items-start gap-3">
                        {/* Left: ticket info */}
                        <div className="flex-1 min-w-0 space-y-2">
                          <div className="flex items-center gap-2 flex-wrap">
                            <span className="font-mono text-xs text-[#FF4500]">#{t.id.slice(0,8).toUpperCase()}</span>
                            <span className="badge-escalated text-xs px-2 py-0.5 rounded capitalize">escalated</span>
                            <div className="flex items-center gap-1 text-xs text-[#666]">
                              {CH_ICON[t.source_channel]}
                              <span>{CHANNEL_LABEL[t.source_channel]||t.source_channel}</span>
                            </div>
                            <span className="text-xs font-medium capitalize" style={{color:PRIORITY_COLOR[t.priority]||"#888"}}>
                              {t.priority} priority
                            </span>
                          </div>
                          <div>
                            <p className="text-sm font-medium text-white">{t.customer_name||"Unknown customer"}</p>
                            <p className="text-xs text-[#555]">{t.customer_email||t.customer_phone||"No contact info"}</p>
                          </div>
                          {t.first_message && (
                            <p className="text-xs text-[#444] bg-[#111] rounded-lg px-3 py-2 truncate">
                              &quot;{t.first_message}&quot;
                            </p>
                          )}
                        </div>
                        {/* Right: time + action hint */}
                        <div className="flex sm:flex-col items-center sm:items-end gap-2 sm:gap-1 shrink-0">
                          <span className="text-xs text-[#444]">{timeAgo(t.created_at)}</span>
                          <span className="text-xs text-[#FF6B00] opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap">
                            Click to handle →
                          </span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {/* Ticket detail drawer (same as tickets tab) */}
              {detail && (
                <div className="fixed inset-0 z-50 flex justify-end" onClick={()=>setDetail(null)}>
                  <div className="w-full sm:max-w-xl h-full overflow-y-auto border-l border-[#1a1a1a] p-4 sm:p-6 space-y-5"
                    style={{background:"#0d0d0d"}} onClick={e=>e.stopPropagation()}>
                    <div className="flex items-start justify-between">
                      <div>
                        <p className="font-mono text-[#FF4500] text-sm">#{detail.id.slice(0,8).toUpperCase()}</p>
                        <p className="font-display text-2xl mt-1">HANDLE TICKET</p>
                      </div>
                      <button onClick={()=>setDetail(null)} className="text-[#555] hover:text-white text-xl mt-1">✕</button>
                    </div>
                    <div className="grid grid-cols-2 gap-2 sm:gap-3">
                      {[
                        {l:"Status", v: <span className={`text-xs px-2 py-0.5 rounded capitalize ${STATUS_CLASS[detail.status]}`}>{detail.status}</span>},
                        {l:"Channel", v: <div className="flex items-center gap-1.5">{CH_ICON[detail.source_channel]}<span className="text-sm">{CHANNEL_LABEL[detail.source_channel]}</span></div>},
                        {l:"Priority", v: <span className="text-sm capitalize" style={{color:PRIORITY_COLOR[detail.priority]}}>{detail.priority}</span>},
                        {l:"Created", v: <span className="text-sm text-[#666]">{timeAgo(detail.created_at)}</span>},
                        {l:"Customer", v: <span className="text-sm text-[#888]">{detail.customer_name||"—"}</span>},
                        {l:"Contact", v: <span className="text-xs text-[#555] break-all">{detail.customer_email||detail.customer_phone||"—"}</span>},
                      ].map(f=>(
                        <div key={f.l} className="bg-[#111] rounded-xl p-3">
                          <p className="text-xs text-[#444] uppercase mb-1">{f.l}</p>
                          {f.v}
                        </div>
                      ))}
                    </div>
                    <div className="bg-[rgba(255,69,0,0.06)] border border-[rgba(255,69,0,0.2)] rounded-xl p-4 space-y-3">
                      <p className="text-xs text-[#FF4500] uppercase tracking-wider font-medium">⚡ Escalated — Take Action</p>
                      <div className="flex flex-wrap gap-2">
                        {[
                          { s:"resolved", label:"✓ Mark Resolved", col:"#22c55e", bg:"rgba(34,197,94,0.1)",  bd:"rgba(34,197,94,0.25)" },
                          { s:"closed",   label:"✕ Close",          col:"#888",    bg:"rgba(136,136,136,0.1)", bd:"rgba(136,136,136,0.25)" },
                          { s:"open",     label:"↺ Reopen to AI",   col:"#3b82f6", bg:"rgba(59,130,246,0.1)", bd:"rgba(59,130,246,0.25)" },
                        ].map(({ s, label, col, bg, bd }) => (
                          <button key={s} disabled={statusLoading || detail.status === s}
                            onClick={() => updateTicketStatus(s)}
                            className="text-xs px-3 py-1.5 rounded-lg font-semibold transition-all disabled:opacity-40"
                            style={{ color: col, background: bg, border: `1px solid ${bd}` }}>
                            {label}
                          </button>
                        ))}
                      </div>
                      <textarea value={statusNote} onChange={e => setStatusNote(e.target.value)}
                        placeholder="Add resolution note (optional)..."
                        className="w-full bg-[#0d0d0d] border border-[#222] text-white text-xs px-3 py-2 rounded-lg resize-none focus:outline-none focus:border-[#FF6B00] transition-all placeholder-[#333]"
                        rows={2}/>
                    </div>
                    <div>
                      <p className="text-xs text-[#444] uppercase tracking-wider mb-3">Conversation ({detail.messages.length} messages)</p>
                      <div className="space-y-3">
                        {detail.messages.map(m=>(
                          <div key={m.id} className={`rounded-xl p-4 ${m.direction==="inbound"?"bg-[#111] border border-[#1a1a1a]":"border border-[rgba(255,107,0,0.15)]"}`}
                            style={m.direction==="outbound"?{background:"rgba(255,107,0,0.05)"}:{}}>
                            <div className="flex items-center justify-between mb-2">
                              <div className="flex items-center gap-2">
                                <span className={`text-xs font-medium ${m.direction==="inbound"?"text-[#3b82f6]":"text-[#FF8C42]"}`}>
                                  {m.direction==="inbound"?"👤 Customer":"🤖 Agent"}
                                </span>
                                <div className="flex items-center gap-1 opacity-50">{CH_ICON[m.channel]}</div>
                              </div>
                              <span className="text-xs text-[#333]">{timeAgo(m.created_at)}</span>
                            </div>
                            <p className="text-sm text-[#ccc] leading-relaxed whitespace-pre-wrap">{m.content}</p>
                            {m.latency_ms && (
                              <p className="text-xs text-[#333] mt-2 font-mono">Response: {(m.latency_ms/1000).toFixed(1)}s</p>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* ══ ALL TICKETS ══ */}
          {tab==="tickets" && (
            <div className="space-y-5 animate-[fade-up_0.4s_ease-out]">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <h1 className="font-display text-2xl sm:text-3xl md:text-4xl">ALL TICKETS</h1>
                  <p className="text-[#444] text-sm mt-1">{ticketTotal} total tickets</p>
                </div>
                <div className="flex gap-2 flex-wrap">
                  {/* Status filter */}
                  <select value={statusFilter} onChange={e=>{setStatusFilter(e.target.value);setTicketPage(1);}}
                    className={inp+" cursor-pointer"} style={{background:"#0d0d0d"}}>
                    <option value="">All Status</option>
                    <option value="open">Open</option>
                    <option value="resolved">Resolved</option>
                    <option value="escalated">Escalated</option>
                  </select>
                  {/* Channel filter */}
                  <select value={channelFilter} onChange={e=>{setChannelFilter(e.target.value);setTicketPage(1);}}
                    className={inp+" cursor-pointer"} style={{background:"#0d0d0d"}}>
                    <option value="">All Channels</option>
                    <option value="email">Gmail</option>
                    <option value="whatsapp">WhatsApp</option>
                    <option value="web_form">Web Form</option>
                  </select>
                </div>
              </div>

              {/* Tickets table */}
              <div className="glass rounded-2xl overflow-hidden">
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[480px]">
                    <thead>
                      <tr className="border-b border-[#1a1a1a]">
                        <th className="px-3 sm:px-4 py-3 text-left text-xs text-[#444] uppercase tracking-wider font-medium whitespace-nowrap">Ticket</th>
                        <th className="px-3 sm:px-4 py-3 text-left text-xs text-[#444] uppercase tracking-wider font-medium whitespace-nowrap">Customer</th>
                        <th className="px-3 sm:px-4 py-3 text-left text-xs text-[#444] uppercase tracking-wider font-medium whitespace-nowrap hidden sm:table-cell">Channel</th>
                        <th className="px-3 sm:px-4 py-3 text-left text-xs text-[#444] uppercase tracking-wider font-medium whitespace-nowrap hidden md:table-cell">Message</th>
                        <th className="px-3 sm:px-4 py-3 text-left text-xs text-[#444] uppercase tracking-wider font-medium whitespace-nowrap">Status</th>
                        <th className="px-3 sm:px-4 py-3 text-left text-xs text-[#444] uppercase tracking-wider font-medium whitespace-nowrap hidden sm:table-cell">Priority</th>
                        <th className="px-3 sm:px-4 py-3 text-left text-xs text-[#444] uppercase tracking-wider font-medium whitespace-nowrap hidden lg:table-cell">Resp. Time</th>
                        <th className="px-3 sm:px-4 py-3 text-left text-xs text-[#444] uppercase tracking-wider font-medium whitespace-nowrap hidden sm:table-cell">Created</th>
                      </tr>
                    </thead>
                    <tbody>
                      {tickets.length === 0 ? (
                        <tr><td colSpan={8} className="px-5 py-12 text-center text-[#333] text-sm">No tickets found</td></tr>
                      ) : tickets.map(t=>(
                        <tr key={t.id} onClick={()=>openDetail(t.id)}
                          className="border-b border-[#0f0f0f] hover:bg-[rgba(255,107,0,0.03)] transition-colors cursor-pointer group">
                          <td className="px-3 sm:px-4 py-3">
                            <span className="font-mono text-xs text-[#FF6B00] group-hover:text-[#FF8C42]">
                              #{t.id.slice(0,8).toUpperCase()}
                            </span>
                          </td>
                          <td className="px-3 sm:px-4 py-3">
                            <div>
                              <p className="text-sm text-white truncate max-w-[100px] sm:max-w-[140px]">{t.customer_name||"—"}</p>
                              <p className="text-xs text-[#444] truncate max-w-[100px] sm:max-w-[140px]">{t.customer_email||t.customer_phone||""}</p>
                            </div>
                          </td>
                          <td className="px-3 sm:px-4 py-3 hidden sm:table-cell">
                            <div className="flex items-center gap-1.5">
                              {CH_ICON[t.source_channel]}
                              <span className="text-xs text-[#666]">{CHANNEL_LABEL[t.source_channel]||t.source_channel}</span>
                            </div>
                          </td>
                          <td className="px-3 sm:px-4 py-3 max-w-[200px] hidden md:table-cell">
                            <p className="text-xs text-[#555] truncate">{t.first_message||"—"}</p>
                          </td>
                          <td className="px-3 sm:px-4 py-3">
                            <span className={`text-xs px-2 py-0.5 rounded font-medium capitalize ${STATUS_CLASS[t.status]||"text-[#666]"}`}>
                              {t.status}
                            </span>
                          </td>
                          <td className="px-3 sm:px-4 py-3 hidden sm:table-cell">
                            <span className="text-xs font-medium capitalize" style={{color:PRIORITY_COLOR[t.priority]||"#888"}}>
                              {t.priority}
                            </span>
                          </td>
                          <td className="px-3 sm:px-4 py-3 font-mono text-xs text-[#555] hidden lg:table-cell">
                            {t.response_time_ms ? `${(t.response_time_ms/1000).toFixed(1)}s` : "—"}
                          </td>
                          <td className="px-3 sm:px-4 py-3 text-xs text-[#444] whitespace-nowrap hidden sm:table-cell">{timeAgo(t.created_at)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {/* Pagination */}
                {ticketTotal > LIMIT && (
                  <div className="px-5 py-3 border-t border-[#1a1a1a] flex items-center justify-between">
                    <span className="text-xs text-[#444]">Page {ticketPage} of {Math.ceil(ticketTotal/LIMIT)}</span>
                    <div className="flex gap-2">
                      <button onClick={()=>setTicketPage(p=>Math.max(1,p-1))} disabled={ticketPage===1}
                        className="text-xs px-3 py-1.5 rounded border border-[#222] text-[#666] hover:border-[#FF6B00] hover:text-[#FF6B00] transition-all disabled:opacity-30">
                        ← Prev
                      </button>
                      <button onClick={()=>setTicketPage(p=>p+1)} disabled={ticketPage>=Math.ceil(ticketTotal/LIMIT)}
                        className="text-xs px-3 py-1.5 rounded border border-[#222] text-[#666] hover:border-[#FF6B00] hover:text-[#FF6B00] transition-all disabled:opacity-30">
                        Next →
                      </button>
                    </div>
                  </div>
                )}
              </div>

              {/* Ticket detail drawer */}
              {detail && (
                <div className="fixed inset-0 z-50 flex justify-end" onClick={()=>setDetail(null)}>
                  <div className="w-full sm:max-w-xl h-full overflow-y-auto border-l border-[#1a1a1a] p-4 sm:p-6 space-y-5"
                    style={{background:"#0d0d0d"}} onClick={e=>e.stopPropagation()}>
                    <div className="flex items-start justify-between">
                      <div>
                        <p className="font-mono text-[#FF6B00] text-sm">#{detail.id.slice(0,8).toUpperCase()}</p>
                        <p className="font-display text-2xl mt-1">TICKET DETAIL</p>
                      </div>
                      <button onClick={()=>setDetail(null)} className="text-[#555] hover:text-white text-xl mt-1">✕</button>
                    </div>

                    {/* Meta */}
                    <div className="grid grid-cols-2 xs:grid-cols-2 gap-2 sm:gap-3">
                      {[
                        {l:"Status", v: <span className={`text-xs px-2 py-0.5 rounded capitalize ${STATUS_CLASS[detail.status]}`}>{detail.status}</span>},
                        {l:"Channel", v: <span className="text-sm">{CHANNEL_LABEL[detail.source_channel]}</span>},
                        {l:"Priority", v: <span className="text-sm capitalize" style={{color:PRIORITY_COLOR[detail.priority]}}>{detail.priority}</span>},
                        {l:"Created", v: <span className="text-sm text-[#666]">{timeAgo(detail.created_at)}</span>},
                        {l:"Customer", v: <span className="text-sm text-[#888]">{detail.customer_name||"—"}</span>},
                        {l:"Contact", v: <span className="text-xs text-[#555] break-all">{detail.customer_email||detail.customer_phone||"—"}</span>},
                      ].map(f=>(
                        <div key={f.l} className="bg-[#111] rounded-xl p-3">
                          <p className="text-xs text-[#444] uppercase mb-1">{f.l}</p>
                          {f.v}
                        </div>
                      ))}
                    </div>

                    {/* Status Update */}
                    <div className="bg-[#111] border border-[#1a1a1a] rounded-xl p-4 space-y-3">
                      <p className="text-xs text-[#444] uppercase tracking-wider font-medium">Update Status</p>
                      <div className="flex flex-wrap gap-2">
                        {[
                          { s:"resolved",  label:"✓ Resolve",  col:"#22c55e", bg:"rgba(34,197,94,0.1)",  bd:"rgba(34,197,94,0.25)" },
                          { s:"escalated", label:"⚠ Escalate", col:"#ef4444", bg:"rgba(239,68,68,0.1)",  bd:"rgba(239,68,68,0.25)" },
                          { s:"open",      label:"↺ Reopen",   col:"#3b82f6", bg:"rgba(59,130,246,0.1)", bd:"rgba(59,130,246,0.25)" },
                          { s:"closed",    label:"✕ Close",    col:"#888",    bg:"rgba(136,136,136,0.1)", bd:"rgba(136,136,136,0.25)" },
                        ].map(({ s, label, col, bg, bd }) => (
                          <button key={s} disabled={statusLoading || detail.status === s}
                            onClick={() => updateTicketStatus(s)}
                            className="text-xs px-3 py-1.5 rounded-lg font-semibold transition-all disabled:opacity-40"
                            style={{ color: col, background: bg, border: `1px solid ${bd}` }}>
                            {label}
                          </button>
                        ))}
                      </div>
                      <textarea value={statusNote} onChange={e => setStatusNote(e.target.value)}
                        placeholder="Add resolution note (optional)..."
                        className="w-full bg-[#0d0d0d] border border-[#222] text-white text-xs px-3 py-2 rounded-lg resize-none focus:outline-none focus:border-[#FF6B00] transition-all placeholder-[#333]"
                        rows={2}/>
                    </div>

                    {/* Conversation */}
                    <div>
                      <p className="text-xs text-[#444] uppercase tracking-wider mb-3">Conversation ({detail.messages.length} messages)</p>
                      <div className="space-y-3">
                        {detail.messages.map(m=>(
                          <div key={m.id} className={`rounded-xl p-4 ${m.direction==="inbound"?"bg-[#111] border border-[#1a1a1a]":"border border-[rgba(255,107,0,0.15)]"}`}
                            style={m.direction==="outbound"?{background:"rgba(255,107,0,0.05)"}:{}}>
                            <div className="flex items-center justify-between mb-2">
                              <span className={`text-xs font-medium ${m.direction==="inbound"?"text-[#3b82f6]":"text-[#FF8C42]"}`}>
                                {m.direction==="inbound"?"👤 Customer":"🤖 Agent"}
                              </span>
                              <span className="text-xs text-[#333]">{timeAgo(m.created_at)}</span>
                            </div>
                            <p className="text-sm text-[#ccc] leading-relaxed whitespace-pre-wrap">{m.content}</p>
                            {m.latency_ms && (
                              <p className="text-xs text-[#333] mt-2 font-mono">Response: {(m.latency_ms/1000).toFixed(1)}s</p>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* ══ CHANNELS ══ */}
          {tab==="channels" && (
            <div className="space-y-6 animate-[fade-up_0.4s_ease-out]">
              <div>
                <h1 className="font-display text-2xl sm:text-3xl md:text-4xl">CHANNELS</h1>
                <p className="text-[#444] text-sm mt-1">Per-channel breakdown — last 24 hours</p>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                {(["email","whatsapp","web_form"] as const).map(ch=>{
                  const m = metrics?.[ch];
                  const resolved = (m?.total_conversations??0)-(m?.escalations??0);
                  const resPct = m?.total_conversations ? (resolved/m.total_conversations*100) : 0;
                  return (
                    <div key={ch} className="glass rounded-2xl p-6 space-y-5">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{background:"rgba(255,107,0,0.1)"}}>
                            {ch==="email"
                              ? <svg width="20" height="20" viewBox="0 0 24 24" fill="none"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" stroke="#FF6B00" strokeWidth="2"/><polyline points="22,6 12,13 2,6" stroke="#FF6B00" strokeWidth="2"/></svg>
                              : ch==="whatsapp"
                                ? <svg width="20" height="20" viewBox="0 0 24 24" fill="none"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" stroke="#FF6B00" strokeWidth="2"/></svg>
                                : <svg width="20" height="20" viewBox="0 0 24 24" fill="none"><rect x="2" y="3" width="20" height="18" rx="3" stroke="#FF6B00" strokeWidth="2"/><path d="M8 10h8M8 14h5" stroke="#FF6B00" strokeWidth="2" strokeLinecap="round"/></svg>
                            }
                          </div>
                          <h3 className="font-semibold">{CHANNEL_LABEL[ch]}</h3>
                        </div>
                        <span className="w-2 h-2 rounded-full bg-[#22c55e] animate-pulse"/>
                      </div>
                      <div className="space-y-2.5">
                        {[
                          {l:"Total Conversations", v:m?.total_conversations??0, col:"white"},
                          {l:"Auto-Resolved",       v:resolved,                  col:"#22c55e"},
                          {l:"Escalated",           v:m?.escalations??0,         col:"#FF8C42"},
                          {l:"Escalation Rate",     v:`${m?.escalation_rate?.toFixed(1)??"0"}%`, col:(m?.escalation_rate??0)>20?"#FF4500":"#22c55e"},
                        ].map(f=>(
                          <div key={f.l} className="flex justify-between items-center py-2 border-b border-[#111]">
                            <span className="text-xs text-[#444]">{f.l}</span>
                            <span className="text-sm font-mono font-semibold" style={{color:f.col}}>{f.v}</span>
                          </div>
                        ))}
                      </div>
                      <div className="space-y-2">
                        <div className="flex justify-between text-xs text-[#444]">
                          <span>Avg Sentiment</span>
                        </div>
                        <SentimentBar value={m?.avg_sentiment??0}/>
                        <div className="flex justify-between text-xs text-[#333] mt-3">
                          <span>Auto-resolution rate</span>
                          <span>{resPct.toFixed(0)}%</span>
                        </div>
                        <div className="h-1.5 rounded-full bg-[#1a1a1a]">
                          <div className="h-full rounded-full transition-all duration-700"
                            style={{width:`${resPct}%`, background:"linear-gradient(90deg,#FF6B00,#22c55e)"}}/>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* ══ CUSTOMERS ══ */}
          {tab==="customers" && (
            <div className="space-y-6 animate-[fade-up_0.4s_ease-out]">
              <div>
                <h1 className="font-display text-2xl sm:text-3xl md:text-4xl">CUSTOMERS</h1>
                <p className="text-[#444] text-sm mt-1">Look up any customer by email or phone</p>
              </div>
              <div className="glass rounded-2xl p-4 sm:p-6 max-w-2xl w-full">
                <div className="flex gap-2 mb-4">
                  {(["email","phone"] as const).map(t=>(
                    <button key={t} onClick={()=>setSearchType(t)}
                      className={`px-4 py-2 rounded-lg text-sm font-medium capitalize transition-all ${searchType===t?"bg-[rgba(255,107,0,0.15)] text-[#FF6B00] border border-[rgba(255,107,0,0.3)]":"text-[#555] hover:text-white border border-transparent"}`}>
                      {t}
                    </button>
                  ))}
                </div>
                <div className="flex flex-col xs:flex-row gap-3">
                  <input className={inp+" flex-1"}
                    placeholder={searchType==="email"?"customer@example.com":"+14155551234"}
                    value={searchQ} onChange={e=>setSearchQ(e.target.value)}
                    onKeyDown={e=>e.key==="Enter"&&lookupCustomer()}/>
                  <button onClick={lookupCustomer} disabled={searchLoading||!searchQ}
                    className="btn-primary px-5 py-2.5 text-sm font-semibold relative z-10 disabled:opacity-50 whitespace-nowrap">
                    {searchLoading?"...":"Search"}
                  </button>
                </div>
                {searchErr && <p className="text-red-400 text-sm mt-3">{searchErr}</p>}
              </div>

              {customer && (
                <div className="glass rounded-2xl p-4 sm:p-6 max-w-2xl w-full animate-[fade-up_0.3s_ease-out]">
                  <div className="flex items-center gap-4 mb-6">
                    <div className="w-14 h-14 rounded-full flex items-center justify-center font-display text-2xl shrink-0"
                      style={{background:"rgba(255,107,0,0.1)",border:"2px solid rgba(255,107,0,0.3)"}}>
                      {(customer.name||customer.email||"?")[0].toUpperCase()}
                    </div>
                    <div className="min-w-0">
                      <h3 className="font-semibold text-lg truncate">{customer.name||"Unknown"}</h3>
                      <p className="text-xs text-[#444] font-mono">{customer.id.slice(0,8).toUpperCase()}</p>
                    </div>
                  </div>
                  <div className="grid grid-cols-1 xs:grid-cols-2 gap-3">
                    {[
                      {l:"Email",         v:customer.email||"—"},
                      {l:"Phone",         v:customer.phone||"—"},
                      {l:"Conversations", v:String(customer.conversations)},
                      {l:"Tickets",       v:String(customer.tickets)},
                      {l:"Member Since",  v:customer.created_at?new Date(customer.created_at).toLocaleDateString():"—"},
                    ].map(f=>(
                      <div key={f.l} className="bg-[#0d0d0d] rounded-xl p-3 sm:p-4">
                        <p className="text-xs text-[#333] uppercase tracking-wider mb-1">{f.l}</p>
                        <p className="text-sm text-white font-mono break-all">{f.v}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </main>
      </div>

      {/* Toast */}
      {toast && (
        <div className={`fixed bottom-6 right-6 z-[100] px-4 py-3 rounded-xl text-sm font-medium border transition-all animate-[fade-up_0.3s_ease-out] ${toast.ok ? "bg-[rgba(34,197,94,0.15)] border-[rgba(34,197,94,0.3)] text-[#22c55e]" : "bg-[rgba(239,68,68,0.15)] border-[rgba(239,68,68,0.3)] text-[#ef4444]"}`}>
          {toast.msg}
        </div>
      )}
    </div>
  );
}

// ─── Recent tickets mini-component ───────────────────────────
function RecentTickets({onOpen}:{onOpen:(id:string)=>void}) {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [err, setErr] = useState(false);
  const load = () => fetch(`${API}/tickets?limit=8`)
    .then(r=>r.ok?r.json():null)
    .then(d=>{ if(d) setTickets(d.tickets); })
    .catch(()=>setErr(true));
  useEffect(()=>{ load(); const iv = setInterval(load, 10000); return ()=>clearInterval(iv); },[]);
  if (err) return <p className="px-5 py-8 text-center text-[#555] text-sm">Cannot reach API — is Docker running?</p>;
  if (!tickets.length) return <p className="px-5 py-8 text-center text-[#333] text-sm">No tickets yet</p>;
  return (
    <div className="divide-y divide-[#0f0f0f]">
      {tickets.map(t=>(
        <div key={t.id} onClick={()=>onOpen(t.id)}
          className="flex items-center gap-3 px-5 py-3 hover:bg-[rgba(255,107,0,0.03)] transition-colors cursor-pointer group">
          <div className="shrink-0">{CH_ICON[t.source_channel]}</div>
          <div className="flex-1 min-w-0">
            <p className="text-sm text-white truncate">{t.customer_name||t.customer_email||"Unknown"}</p>
            <p className="text-xs text-[#333] truncate">{t.first_message||"—"}</p>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <span className={`text-xs px-2 py-0.5 rounded capitalize ${STATUS_CLASS[t.status]}`}>{t.status}</span>
            <span className="text-xs text-[#333]">{timeAgo(t.created_at)}</span>
          </div>
        </div>
      ))}
    </div>
  );
}
