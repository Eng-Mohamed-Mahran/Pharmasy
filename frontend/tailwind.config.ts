import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: { sans: ["Cairo", "Segoe UI", "Tahoma", "sans-serif"] },
      colors: {
        teal: {
          50: "#eef8f6", 100: "#d7f0ec", 500: "#12968b", 600: "#0f766e",
          700: "#0d4f4a", 800: "#0a3d3a", 900: "#062e2c",
        },
      },
      boxShadow: { card: "0 1px 2px rgba(11,46,44,.06), 0 8px 24px -12px rgba(11,46,44,.18)" },
    },
  },
  plugins: [],
};
export default config;
