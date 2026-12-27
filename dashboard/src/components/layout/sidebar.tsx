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
      <h3
        className="mb-1 px-3 font-mono uppercase"
        style={{ color: "#5a6052", fontSize: "11px", letterSpacing: "0.08em" }}
      >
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
                "flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                active
                  ? ""
                  : "hover:bg-white/60",
              )}
              style={
                active
                  ? { background: "#d6f24b", color: "#10130c" }
                  : { color: "#4d5247" }
              }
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
    <aside
      className="flex h-screen shrink-0 flex-col"
      style={{ width: 240, background: "#f5f5f1", borderRight: "1px solid #e8e8e1" }}
    >
      {/* Brand */}
      <div
        className="flex h-14 items-center gap-2.5 px-4"
        style={{ borderBottom: "1px solid #e8e8e1" }}
      >
        <div
          className="flex h-7 w-7 items-center justify-center rounded-md"
          style={{ background: "#d6f24b" }}
        >
          <Zap className="h-4 w-4" style={{ color: "#10130c" }} />
        </div>
        <span
          className="text-base font-semibold tracking-tight"
          style={{ color: "#10130c" }}
        >
          Outreach Agent
        </span>
      </div>

      {/* Nav */}
      <div className="flex-1 overflow-y-auto px-2.5 py-4">
        <NavSection title="Operations" items={OPERATIONS_NAV} />
        <NavSection title="Monitoring" items={MONITORING_NAV} />
      </div>

      {/* Footer */}
      <div className="px-4 py-3" style={{ borderTop: "1px solid #e8e8e1" }}>
        <div className="flex items-center gap-2 text-xs" style={{ color: "#5a6052" }}>
          <div
            className="h-2 w-2 rounded-full"
            style={{ background: "#1f6b45" }}
          />
          Agent active
        </div>
      </div>
    </aside>
  );
}
