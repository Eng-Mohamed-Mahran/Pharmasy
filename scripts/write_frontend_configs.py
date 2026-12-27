import os

BASE = "/workspace/pharmacy-network-v2/frontend"

FILES = {
"next.config.mjs": '''/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  env: {
    NEXT_PUBLIC_API_BASE: process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8000",
  },
};
export default nextConfig;
''',

"postcss.config.mjs": '''export default {
  plugins: { tailwindcss: {}, autoprefixer: {} },
};
''',

"tailwind.config.ts": '''import type { Config } from "tailwindcss";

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
''',

"tsconfig.json": '''{
  "compilerOptions": {
    "target": "ES2020",
    "lib": ["dom", "dom.iterable", "esnext"],
    "allowJs": true,
    "skipLibCheck": true,
    "strict": true,
    "noEmit": true,
    "esModuleInterop": true,
    "module": "esnext",
    "moduleResolution": "bundler",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "jsx": "preserve",
    "incremental": true,
    "plugins": [{ "name": "next" }],
    "paths": { "@/*": ["./*"] }
  },
  "include": ["next-env.d.ts", "**/*.ts", "**/*.tsx", ".next/types/**/*.ts"],
  "exclude": ["node_modules"]
}
''',

"app/globals.css": '''@tailwind base;
@tailwind components;
@tailwind utilities;

@font-face {
  font-family: "Cairo";
  font-style: normal;
  font-weight: 100 900;
  font-display: swap;
  src: url("/fonts/cairo-400-arabic.woff2") format("woff2");
  unicode-range: U+0600-06FF, U+0750-077F, U+08A0-08FF, U+200C-200E, U+2010-2011, U+FB50-FDFF, U+FE70-FEFF;
}
@font-face {
  font-family: "Cairo";
  font-style: normal;
  font-weight: 100 900;
  font-display: swap;
  src: url("/fonts/cairo-400-latin.woff2") format("woff2");
  unicode-range: U+0000-00FF, U+2000-206F, U+20AC;
}

:root { color-scheme: light; }

html { direction: rtl; }

body {
  @apply bg-slate-50 text-slate-900 font-sans antialiased;
  background-image: radial-gradient(1200px 500px at 100% -10%, #e6f5f2 0%, transparent 60%);
}

.card { @apply bg-white border border-slate-200 rounded-2xl shadow-card; }
.btn { @apply inline-flex items-center justify-center gap-2 rounded-xl bg-teal-600 px-4 py-2 text-white font-semibold text-sm hover:bg-teal-700 disabled:opacity-50 disabled:cursor-not-allowed transition; }
.btn-ghost { @apply inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2 text-slate-800 font-semibold text-sm hover:bg-teal-50 transition; }
.btn-sm { @apply px-3 py-1.5 text-xs rounded-lg; }
.input { @apply w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-teal-100 focus:border-teal-500; }
.label { @apply block text-xs font-semibold text-slate-600 mb-1; }
.th { @apply text-right text-[11px] font-semibold uppercase tracking-wide text-slate-500 bg-slate-50 px-3 py-2 border-b border-slate-200; }
.td { @apply px-3 py-2 border-b border-slate-100 text-sm align-middle; }
.mono { font-family: ui-monospace, "Cascadia Mono", Consolas, monospace; letter-spacing: .01em; }
''',

"app/layout.tsx": '''import type { Metadata } from "next";
import "./globals.css";
import { AuthProvider } from "@/lib/auth";

export const metadata: Metadata = {
  title: "منظومة ربط الصيدليات ومخازن الأدوية",
  description: "منظومة إلكترونية تربط صيدليات مصر بمخازن الأدوية — روشتات إلكترونية، صرف آمن، ومخزون موحد",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ar" dir="rtl">
      <body>
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
''',
}

for path, content in FILES.items():
    full = os.path.join(BASE, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as fh:
        fh.write(content)
    print("wrote", path)
