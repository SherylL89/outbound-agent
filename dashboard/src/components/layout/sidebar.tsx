"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import { OPERATIONS_NAV, MONITORING_NAV, type NavItem } from "@/lib/constants";
import { Moon, Sun, Zap } from "lucide-react";
import { useTheme } from "next-themes";

function NavSection({ title, items }: { title: string; items: NavItem[] }) {
  const pathname = usePathname();
  return (
    <div className="mb-5">
      <h3
        className="mb-1.5 px-3 font-mono text-[11px] uppercase tracking-[0.08em]"
        style={{ color: "rgba(238,240,232,0.4)" }}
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
                "flex items-center gap-2.5 rounded-lg px-3 py-2 text-[14px] font-medium transition-colors",
                active
                  ? ""
                  : "hover:bg-[#181c13]",
              )}
              style={
                active
                  ? { background: "#d6f24b", color: "#10130c" }
                  : { color: "rgba(238,240,232,0.7)" }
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
  const { theme, setTheme } = useTheme();

  return (
    <aside
      className="flex h-screen shrink-0 flex-col"
      style={{ width: 240, background: "#10130c" }}
    >
      {/* Brand */}
      <div
        className="flex h-14 items-center gap-2 px-4"
        style={{ borderBottom: "1px solid rgba(238,240,232,0.14)" }}
      >
        <div
          className="flex h-7 w-7 items-center justify-center rounded-md"
          style={{ background: "#d6f24b" }}
        >
          <Zap className="h-4 w-4" style={{ color: "#10130c" }} />
        </div>
        <span
          className="text-[16px] font-semibold tracking-[-0.02em]"
          style={{ color: "#eef0e8" }}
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
      <div className="p-3" style={{ borderTop: "1px solid rgba(238,240,232,0.14)" }}>
        <button
          className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-[13px] transition-colors hover:bg-[#181c13]"
          style={{ color: "rgba(238,240,232,0.5)" }}
          onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
        >
          <Sun className="h-4 w-4 rotate-0 scale-100 transition-all dark:-rotate-90 dark:scale-0" />
          <Moon className="absolute h-4 w-4 rotate-90 scale-0 transition-all dark:rotate-0 dark:scale-100" />
          <span className="ml-4">Toggle theme</span>
        </button>
      </div>
    </aside>
  );
}
