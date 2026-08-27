/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          DEFAULT: "#0D1B1E",   // ledger background
          surface: "#132A2D",
          raised: "#1B3438",
          border: "#264744",
        },
        paper: {
          DEFAULT: "#EAF3F1",
          muted: "#93AFAB",
          dim: "#6C8985",
        },
        gold: {
          DEFAULT: "#E8A33D",
          soft: "#F2C077",
          dim: "#8A6428",
        },
        coral: {
          DEFAULT: "#E85D4E",
          soft: "#F0897C",
        },
        mint: {
          DEFAULT: "#4ADE9B",
          soft: "#8CEFC1",
        },
      },
      fontFamily: {
        display: ["Fraunces", "serif"],
        body: ["'IBM Plex Sans'", "sans-serif"],
        mono: ["'IBM Plex Mono'", "monospace"],
      },
      boxShadow: {
        card: "0 1px 0 rgba(234,243,241,0.06), 0 8px 24px -12px rgba(0,0,0,0.6)",
      },
      backgroundImage: {
        grain: "radial-gradient(circle at 1px 1px, rgba(234,243,241,0.035) 1px, transparent 0)",
      },
    },
  },
  plugins: [],
}
