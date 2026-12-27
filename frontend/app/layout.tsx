import type { Metadata } from "next";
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
