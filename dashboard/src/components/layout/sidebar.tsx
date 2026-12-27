"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { CRM_NAV, DEV_TOOLS_NAV, type NavItem } from "@/lib/constants";

function NavSection({ title, items }: { title: string; items: NavItem[] }) {
  const pathname = usePathname();
  return (
    <div className="md:mb-8">
      <h3 className="sidebar-label hidden md:block mb-2 px-3 font-mono uppercase tracking-[.12em] text-[11px]">
        {title}
      </h3>
      <nav aria-label={title} className="flex gap-1 md:flex-col">
        {items.map((item) => {
          const active =
            item.href === "/"
              ? pathname === "/"
              : pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              aria-current={active ? "page" : undefined}
              className="sidebar-link flex items-center gap-3 rounded-lg px-3 py-3 text-sm font-medium whitespace-nowrap transition-colors"
            >
              <item.icon className="size-[18px] shrink-0" strokeWidth={1.75} />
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
    <aside className="sidebar flex shrink-0 flex-col md:h-dvh md:w-56 xl:w-60">
      <Link href="/" className="mx-4 border-b border-sidebar-border px-3 py-3 text-[23px] font-semibold tracking-[-0.055em] md:py-7">
        Outreach <span className="text-lime">OS</span>
      </Link>
      <div className="flex gap-1 overflow-auto p-2 md:block md:flex-1 md:px-4 md:py-7">
        <NavSection title="Outreach" items={CRM_NAV} />
        <NavSection title="Dev Tools" items={DEV_TOOLS_NAV} />
      </div>
      <div className="sidebar-status mx-4 hidden items-center gap-3 border-t border-sidebar-border px-3 py-6 text-sm md:flex">
        <span className="size-2 rounded-full bg-lime ring-4 ring-lime/10" />
        Agent active
      </div>
    </aside>
  );
}
