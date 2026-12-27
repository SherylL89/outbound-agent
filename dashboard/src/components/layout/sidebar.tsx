"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import { OPERATIONS_NAV, MONITORING_NAV, type NavItem } from "@/lib/constants";
import { Zap } from "lucide-react";

function NavSection({ title, items }: { title: string; items: NavItem[] }) {
  const pathname = usePathname();
  return (
    <div className="mb-4">
      <h3 className="sidebar-label mb-1 px-3 font-mono uppercase">
        {title}
      </h3>
      <nav className="space-y-0.5">
        {items.map((item) => {
          const active =
            item.href === "/"
              ? pathname === "/"
              : pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "sidebar-link flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                active ? "sidebar-link-active" : "",
              )}
            >
              <item.icon className="h-4 w-4 shrink-0" />
              {item.label}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}

export function Sidebar() {
  return (
    <aside className="sidebar flex h-screen w-60 shrink-0 flex-col">
      {/* Brand */}
      <div className="sidebar-brand flex h-14 items-center gap-2.5 px-4">
        <div className="sidebar-icon flex h-7 w-7 items-center justify-center rounded-md">
          <Zap className="h-4 w-4" />
        </div>
        <span className="text-base font-semibold tracking-tight">
          Outreach Agent
        </span>
      </div>

      {/* Nav */}
      <div className="flex-1 overflow-y-auto px-2.5 py-4">
        <NavSection title="Operations" items={OPERATIONS_NAV} />
        <NavSection title="Monitoring" items={MONITORING_NAV} />
      </div>

      {/* Footer */}
      <div className="sidebar-footer px-4 py-3">
        <div className="sidebar-status flex items-center gap-2 text-xs">
          <div className="sidebar-status-dot h-2 w-2 rounded-full" />
          Agent active
        </div>
      </div>
    </aside>
  );
}
