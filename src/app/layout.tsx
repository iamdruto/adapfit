import type { Metadata, Viewport } from "next";
import "./globals.css";
import { auth } from "@/lib/auth";
import Sidebar from "@/components/Sidebar";
import BottomNav from "@/components/BottomNav";

export const metadata: Metadata = {
  title: "AdapFit",
  description: "Adaptive fitness + meal prep",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const session = await auth();
  const user = session?.user || null;
  const isLoginPage = false; // Layout always renders; login page uses its own body class

  return (
    <html lang="en">
      <body>
        {user ? (
          <div className="app-shell">
            <Sidebar user={user} />
            <main className="main">{children}</main>
            <BottomNav />
          </div>
        ) : (
          children
        )}
      </body>
    </html>
  );
}
