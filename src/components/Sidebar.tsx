"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

interface SidebarProps {
  user: { name?: string | null; image?: string | null; email?: string | null } | null;
  mascotState?: string;
}

const NAV_ITEMS = [
  { href: "/", label: "Tracker", icon: "📊" },
  { href: "/workout", label: "Workout", icon: "💪" },
  { href: "/meals", label: "Meals", icon: "🍽" },
  { href: "/swiper", label: "Swiper", icon: "👆" },
  { href: "/profile", label: "Profile", icon: "⚙️" },
];

export default function Sidebar({ user, mascotState = "idle" }: SidebarProps) {
  const pathname = usePathname();

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="sidebar-brand-pill">
          <span className="sidebar-logo">ADAPFIT</span>
        </div>
      </div>

      {user && (
        <div className="sidebar-user">
          {user.image ? (
            <img src={user.image} alt="" className="sidebar-avatar" referrerPolicy="no-referrer" />
          ) : (
            <div className="sidebar-avatar" />
          )}
          <span className="sidebar-username">{user.name || user.email}</span>
        </div>
      )}

      <div className="sidebar-mascot">
        <img
          src={`/mascot/${mascotState}.png`}
          alt="AdapFit mascot"
          className={`mascot-img mascot-${mascotState}`}
          style={{ width: 80, height: 80 }}
        />
      </div>

      <nav className="sidebar-nav">
        {NAV_ITEMS.map((item) => {
          const isActive = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`nav-link ${isActive ? "active" : ""}`}
            >
              <span className="nav-icon">{item.icon}</span>
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="sidebar-footer">
        <Link href="/api/auth/signout" className="sidebar-logout">
          Logout
        </Link>
      </div>
    </aside>
  );
}
