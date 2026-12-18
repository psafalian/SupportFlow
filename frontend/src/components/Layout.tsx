import { useQueryClient } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";

import { api } from "../api";
import type { Me, Organization } from "../types";
import { Button, Select } from "./ui";

export function Layout({
  me,
  organization,
  onOrganizationChange,
  children,
}: {
  me: Me;
  organization: Organization;
  onOrganizationChange: (slug: string) => void;
  children: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const client = useQueryClient();
  const navigate = useNavigate();
  const signOut = async () => {
    await api("/api/auth/logout/", { method: "POST" });
    client.clear();
    navigate("/");
    window.location.reload();
  };
  const links: Array<[string, string]> = [
    ["/", "Overview"],
    ["/tickets", "Ticket inbox"],
    ["/settings", "Organization"],
  ];

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[260px_1fr]">
      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-800 bg-slate-950/95 px-4 py-3 backdrop-blur lg:hidden">
        <Brand />
        <Button variant="secondary" aria-expanded={open} aria-controls="mobile-navigation" onClick={() => setOpen(!open)}>Menu</Button>
      </header>
      <aside id="mobile-navigation" className={`${open ? "block" : "hidden"} border-r border-slate-800 bg-slate-950 p-5 lg:sticky lg:top-0 lg:block lg:h-screen`}>
        <div className="hidden lg:block"><Brand /></div>
        <div className="mt-7 grid gap-2">
          <label className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500" htmlFor="organization">Workspace</label>
          <Select id="organization" value={organization.slug} onChange={(event) => { onOrganizationChange(event.target.value); setOpen(false); }}>
            {me.organizations.map((item) => <option key={item.slug} value={item.slug}>{item.name}</option>)}
          </Select>
          <span className="text-xs capitalize text-cyan-300">{organization.role}</span>
        </div>
        <nav aria-label="Primary" className="mt-8 grid gap-1">
          {links.map(([href, label]) => (
            <NavLink key={href} to={href} end={href === "/"} onClick={() => setOpen(false)} className={({ isActive }) => `rounded-lg px-3 py-2.5 text-sm font-medium transition ${isActive ? "bg-cyan-400/10 text-cyan-200" : "text-slate-400 hover:bg-slate-900 hover:text-slate-100"}`}>
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-10 border-t border-slate-800 pt-5">
          <p className="truncate text-sm font-medium">{me.user.display_name}</p>
          <p className="truncate text-xs text-slate-500">{me.user.email}</p>
          <Button className="mt-4 w-full" variant="secondary" onClick={() => void signOut()}>Sign out</Button>
        </div>
      </aside>
      <main className="min-w-0 px-4 py-7 sm:px-7 lg:px-10 lg:py-10">
        <div className="mx-auto max-w-7xl">{children}</div>
      </main>
    </div>
  );
}

function Brand() {
  return <div className="flex items-center gap-3"><span aria-hidden="true" className="grid size-9 place-items-center rounded-xl bg-cyan-400 font-black text-slate-950">S</span><span className="text-lg font-bold tracking-tight">SupportFlow</span></div>;
}

