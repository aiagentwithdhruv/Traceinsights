import "./globals.css";
import Link from "next/link";

export const metadata = {
  title: "TraceInsights",
  description: "Trace clustering and insights dashboard",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="min-h-screen">
          <nav className="border-b border-slate-800 bg-slate-900">
            <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
              <div className="text-xl font-semibold">TraceInsights</div>
              <div className="flex gap-4 text-sm text-slate-300">
                <Link href="/">Overview</Link>
                <Link href="/clusters">Clusters</Link>
              </div>
            </div>
          </nav>
          <main className="mx-auto max-w-6xl px-6 py-6">{children}</main>
        </div>
      </body>
    </html>
  );
}
