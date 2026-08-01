import Link from "next/link";
import { ReactNode } from "react";

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <div dir="rtl" className="min-h-screen flex flex-col">
      <header className="bg-primary-800 text-white shadow-lg">
        <nav className="max-w-6xl mx-auto px-4 py-4 flex items-center justify-between">
          <Link href="/" className="text-xl font-bold flex items-center gap-2">
            <span className="text-2xl">⚽</span>
            <span>منصة التنبؤ بنتائج المباريات</span>
          </Link>
          <div className="flex gap-6 text-sm">
            <Link href="/" className="hover:underline">
              المباريات
            </Link>
            <Link href="/stats" className="hover:underline">
              لوحة الإحصائيات
            </Link>
          </div>
        </nav>
      </header>
      <main className="flex-1 max-w-6xl w-full mx-auto px-4 py-6">
        {children}
      </main>
      <footer className="bg-gray-900 text-gray-400 text-center py-4 text-sm">
        منصة تحليل المباريات والتنبؤ بنتائجها — FastAPI + Next.js + PostgreSQL + Redis
      </footer>
    </div>
  );
}

