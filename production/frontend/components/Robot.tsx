"use client";
export default function Robot() {
  return (
    <div className="relative flex items-center justify-center w-full h-full select-none">
      {/* Ambient glow */}
      <div className="absolute w-full h-full rounded-full opacity-20 animate-[glow-pulse_2.5s_ease-in-out_infinite] pointer-events-none"
        style={{ background: "radial-gradient(circle, #FF6B00 0%, transparent 70%)" }} />

      {/* Robot container — fluid, bobs up/down */}
      <div className="relative w-full h-full animate-bob">
        <svg viewBox="0 0 280 420" fill="none" xmlns="http://www.w3.org/2000/svg"
          className="w-full h-full drop-shadow-2xl" preserveAspectRatio="xMidYMid meet">
          <defs>
            <radialGradient id="eyeGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#FF8C42" />
              <stop offset="100%" stopColor="#FF4500" />
            </radialGradient>
            <linearGradient id="bodyGrad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#1a1a1a" />
              <stop offset="100%" stopColor="#0d0d0d" />
            </linearGradient>
            <linearGradient id="accentGrad" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#FF6B00" />
              <stop offset="100%" stopColor="#FF4500" />
            </linearGradient>
            <filter id="glow">
              <feGaussianBlur stdDeviation="3" result="blur" />
              <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
            </filter>
            <filter id="strongGlow">
              <feGaussianBlur stdDeviation="6" result="blur" />
              <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
            </filter>
          </defs>

          {/* ── ANTENNA ── */}
          <line x1="140" y1="20" x2="140" y2="55" stroke="#333" strokeWidth="3" strokeLinecap="round"/>
          <circle cx="140" cy="14" r="8" fill="url(#accentGrad)" filter="url(#strongGlow)" className="animate-[glow-pulse_1.5s_ease-in-out_infinite]"/>
          <circle cx="140" cy="14" r="4" fill="#FF8C42"/>

          {/* ── HEAD ── */}
          <rect x="70" y="55" width="140" height="110" rx="18" fill="url(#bodyGrad)" stroke="#2a2a2a" strokeWidth="2"/>
          <rect x="76" y="61" width="128" height="4" rx="2" fill="rgba(255,107,0,0.15)"/>
          <rect x="70" y="85" width="6" height="30" rx="3" fill="#FF6B00" opacity="0.7"/>
          <rect x="204" y="85" width="6" height="30" rx="3" fill="#FF6B00" opacity="0.7"/>

          {/* Eyes */}
          <rect x="88" y="78" width="42" height="28" rx="8" fill="#0a0a0a" stroke="#333" strokeWidth="1.5"/>
          <rect x="150" y="78" width="42" height="28" rx="8" fill="#0a0a0a" stroke="#333" strokeWidth="1.5"/>
          <ellipse cx="109" cy="92" rx="12" ry="10" fill="url(#eyeGlow)" filter="url(#strongGlow)" className="animate-[glow-pulse_2s_ease-in-out_infinite]"/>
          <ellipse cx="171" cy="92" rx="12" ry="10" fill="url(#eyeGlow)" filter="url(#strongGlow)" className="animate-[glow-pulse_2s_ease-in-out_infinite]" style={{animationDelay:"0.3s"}}/>
          <ellipse cx="104" cy="88" rx="4" ry="3" fill="rgba(255,220,180,0.6)"/>
          <ellipse cx="166" cy="88" rx="4" ry="3" fill="rgba(255,220,180,0.6)"/>

          {/* Mouth / speaker grille */}
          <rect x="95" y="118" width="90" height="28" rx="6" fill="#0d0d0d" stroke="#2a2a2a" strokeWidth="1.5"/>
          <line x1="105" y1="127" x2="105" y2="137" stroke="#FF6B00" strokeWidth="2" strokeLinecap="round" opacity="0.8"/>
          <line x1="115" y1="124" x2="115" y2="140" stroke="#FF6B00" strokeWidth="2" strokeLinecap="round"/>
          <line x1="125" y1="127" x2="125" y2="137" stroke="#FF6B00" strokeWidth="2" strokeLinecap="round" opacity="0.8"/>
          <line x1="135" y1="122" x2="135" y2="142" stroke="#FF8C42" strokeWidth="2" strokeLinecap="round"/>
          <line x1="145" y1="124" x2="145" y2="140" stroke="#FF6B00" strokeWidth="2" strokeLinecap="round" opacity="0.8"/>
          <line x1="155" y1="127" x2="155" y2="137" stroke="#FF6B00" strokeWidth="2" strokeLinecap="round"/>
          <line x1="165" y1="124" x2="165" y2="140" stroke="#FF8C42" strokeWidth="2" strokeLinecap="round"/>
          <line x1="175" y1="127" x2="175" y2="137" stroke="#FF6B00" strokeWidth="2" strokeLinecap="round" opacity="0.8"/>

          {/* ── NECK ── */}
          <rect x="118" y="165" width="44" height="20" rx="4" fill="#161616" stroke="#2a2a2a" strokeWidth="1.5"/>
          <rect x="126" y="169" width="28" height="3" rx="1.5" fill="rgba(255,107,0,0.3)"/>
          <rect x="126" y="175" width="28" height="3" rx="1.5" fill="rgba(255,107,0,0.3)"/>

          {/* ── BODY ── */}
          <rect x="55" y="185" width="170" height="150" rx="16" fill="url(#bodyGrad)" stroke="#2a2a2a" strokeWidth="2"/>
          <rect x="65" y="191" width="150" height="4" rx="2" fill="rgba(255,107,0,0.1)"/>
          <rect x="80" y="205" width="120" height="80" rx="10" fill="#0d0d0d" stroke="#2a2a2a" strokeWidth="1.5"/>
          <circle cx="140" cy="245" r="24" fill="#0a0a0a" stroke="#333" strokeWidth="2"/>
          <circle cx="140" cy="245" r="16" fill="rgba(255,107,0,0.08)" stroke="#FF6B00" strokeWidth="1.5" className="animate-[spin-slow_6s_linear_infinite]"/>
          <circle cx="140" cy="245" r="10" fill="url(#accentGrad)" filter="url(#strongGlow)" className="animate-[glow-pulse_1.8s_ease-in-out_infinite]"/>
          <circle cx="140" cy="245" r="5" fill="#FF8C42"/>
          <circle cx="95" cy="225" r="5" fill="#FF6B00" className="animate-[glow-pulse_1.2s_ease-in-out_infinite]"/>
          <circle cx="112" cy="225" r="5" fill="#22c55e" className="animate-[glow-pulse_1.8s_ease-in-out_infinite]" style={{animationDelay:"0.4s"}}/>
          <circle cx="168" cy="225" r="5" fill="#3b82f6" className="animate-[glow-pulse_2.1s_ease-in-out_infinite]" style={{animationDelay:"0.8s"}}/>
          <circle cx="185" cy="225" r="5" fill="#FF6B00" className="animate-[glow-pulse_1.5s_ease-in-out_infinite]" style={{animationDelay:"0.2s"}}/>
          <line x1="90" y1="300" x2="190" y2="300" stroke="#2a2a2a" strokeWidth="2"/>
          <line x1="90" y1="308" x2="190" y2="308" stroke="#2a2a2a" strokeWidth="2"/>
          <line x1="90" y1="316" x2="190" y2="316" stroke="#2a2a2a" strokeWidth="2"/>
          <rect x="130" y="297" width="20" height="22" rx="2" fill="rgba(255,107,0,0.08)" stroke="rgba(255,107,0,0.2)" strokeWidth="1"/>

          {/* ── LEFT ARM (waving) ── */}
          <g style={{ transformOrigin: "55px 205px" }} className="animate-wave">
            <rect x="22" y="185" width="33" height="105" rx="16" fill="url(#bodyGrad)" stroke="#2a2a2a" strokeWidth="2"/>
            <circle cx="55" cy="200" r="12" fill="#161616" stroke="#333" strokeWidth="2"/>
            <circle cx="55" cy="200" r="6" fill="rgba(255,107,0,0.4)"/>
            <rect x="28" y="220" width="21" height="4" rx="2" fill="rgba(255,107,0,0.3)"/>
            <ellipse cx="38" cy="295" rx="16" ry="14" fill="#161616" stroke="#2a2a2a" strokeWidth="2"/>
            <rect x="24" y="272" width="8" height="20" rx="4" fill="#1a1a1a" stroke="#2a2a2a" strokeWidth="1.5"/>
            <rect x="34" y="268" width="8" height="24" rx="4" fill="#1a1a1a" stroke="#2a2a2a" strokeWidth="1.5"/>
            <rect x="44" y="270" width="8" height="22" rx="4" fill="#1a1a1a" stroke="#2a2a2a" strokeWidth="1.5"/>
          </g>

          {/* ── RIGHT ARM (idle) ── */}
          <rect x="225" y="185" width="33" height="105" rx="16" fill="url(#bodyGrad)" stroke="#2a2a2a" strokeWidth="2"/>
          <circle cx="225" cy="200" r="12" fill="#161616" stroke="#333" strokeWidth="2"/>
          <circle cx="225" cy="200" r="6" fill="rgba(255,107,0,0.4)"/>
          <rect x="231" y="220" width="21" height="4" rx="2" fill="rgba(255,107,0,0.3)"/>
          <ellipse cx="241" cy="295" rx="16" ry="14" fill="#161616" stroke="#2a2a2a" strokeWidth="2"/>

          {/* ── LEGS ── */}
          <rect x="95" y="335" width="40" height="65" rx="12" fill="url(#bodyGrad)" stroke="#2a2a2a" strokeWidth="2"/>
          <rect x="145" y="335" width="40" height="65" rx="12" fill="url(#bodyGrad)" stroke="#2a2a2a" strokeWidth="2"/>
          <rect x="97" y="360" width="36" height="8" rx="4" fill="#0d0d0d" stroke="#333" strokeWidth="1"/>
          <rect x="147" y="360" width="36" height="8" rx="4" fill="#0d0d0d" stroke="#333" strokeWidth="1"/>
          <rect x="88" y="393" width="54" height="22" rx="8" fill="#161616" stroke="#2a2a2a" strokeWidth="2"/>
          <rect x="138" y="393" width="54" height="22" rx="8" fill="#161616" stroke="#2a2a2a" strokeWidth="2"/>
          <rect x="96" y="401" width="38" height="4" rx="2" fill="rgba(255,107,0,0.3)"/>
          <rect x="146" y="401" width="38" height="4" rx="2" fill="rgba(255,107,0,0.3)"/>
        </svg>
      </div>

      {/* Scan line */}
      <div className="absolute inset-0 pointer-events-none overflow-hidden rounded-xl">
        <div className="w-full h-8 animate-scan opacity-10"
          style={{ background: "linear-gradient(180deg, transparent, rgba(255,107,0,0.4), transparent)" }} />
      </div>
    </div>
  );
}
