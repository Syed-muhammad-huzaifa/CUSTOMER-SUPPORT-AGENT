import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    screens: {
      xs: "375px",
      sm: "640px",
      md: "768px",
      lg: "1024px",
      xl: "1280px",
      "2xl": "1536px",
    },
    extend: {
      colors: {
        brand: {
          black: "#0a0a0a",
          soft: "#111111",
          card: "#161616",
          border: "#222222",
          orange: "#FF6B00",
          bright: "#FF8C42",
          deep: "#FF4500",
        },
      },
      animation: {
        bob: "bob 3s ease-in-out infinite",
        wave: "wave 2s ease-in-out infinite",
        "glow-pulse": "glow-pulse 2.5s ease-in-out infinite",
        "fade-up": "fade-up 0.7s ease-out forwards",
        "spin-slow": "spin 8s linear infinite",
        scan: "scan 4s linear infinite",
        flicker: "flicker 3s step-end infinite",
      },
      keyframes: {
        bob: {
          "0%,100%": { transform: "translateY(0) rotate(0deg)" },
          "30%": { transform: "translateY(-12px) rotate(-3deg)" },
          "70%": { transform: "translateY(-6px) rotate(2deg)" },
        },
        wave: {
          "0%,100%": { transform: "rotate(-20deg)" },
          "50%": { transform: "rotate(20deg)" },
        },
        "glow-pulse": {
          "0%,100%": { opacity: "0.5" },
          "50%": { opacity: "1" },
        },
        "fade-up": {
          from: { opacity: "0", transform: "translateY(24px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
        scan: {
          "0%": { transform: "translateY(-10%)" },
          "100%": { transform: "translateY(110%)" },
        },
        flicker: {
          "0%,19%,21%,23%,25%,54%,56%,100%": { opacity: "1" },
          "20%,24%,55%": { opacity: "0.4" },
        },
      },
    },
  },
  plugins: [],
};
export default config;
