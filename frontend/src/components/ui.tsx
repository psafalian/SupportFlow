import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";

export function Button({
  className = "",
  variant = "primary",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "danger" }) {
  const variants = {
    primary: "bg-cyan-400 text-slate-950 hover:bg-cyan-300 focus-visible:outline-cyan-300",
    secondary: "border border-slate-600 bg-slate-800 text-slate-100 hover:bg-slate-700 focus-visible:outline-slate-400",
    danger: "border border-rose-500/50 bg-rose-500/10 text-rose-200 hover:bg-rose-500/20 focus-visible:outline-rose-400",
  };
  return (
    <button
      className={`inline-flex min-h-10 items-center justify-center rounded-lg px-4 py-2 text-sm font-semibold transition focus-visible:outline-2 focus-visible:outline-offset-2 disabled:cursor-not-allowed disabled:opacity-50 ${variants[variant]} ${className}`}
      {...props}
    />
  );
}

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="grid gap-1.5 text-sm font-medium text-slate-200">
      <span>{label}</span>
      {children}
      {hint && <span className="text-xs font-normal text-slate-400">{hint}</span>}
    </label>
  );
}

const controlClass = "min-h-11 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-slate-100 outline-none placeholder:text-slate-500 focus:border-cyan-400 focus:ring-2 focus:ring-cyan-400/20";

export function Input(props: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={`${controlClass} ${props.className ?? ""}`} {...props} />;
}

export function Select(props: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={`${controlClass} ${props.className ?? ""}`} {...props} />;
}

export function Textarea(props: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={`${controlClass} min-h-28 resize-y ${props.className ?? ""}`} {...props} />;
}

export function Card({ className = "", children }: { className?: string; children: ReactNode }) {
  return <section className={`rounded-2xl border border-slate-800 bg-slate-900/70 p-5 shadow-xl shadow-black/5 ${className}`}>{children}</section>;
}

export function Alert({ children, tone = "error" }: { children: ReactNode; tone?: "error" | "info" | "success" }) {
  const colors = {
    error: "border-rose-500/40 bg-rose-500/10 text-rose-100",
    info: "border-cyan-500/40 bg-cyan-500/10 text-cyan-100",
    success: "border-emerald-500/40 bg-emerald-500/10 text-emerald-100",
  };
  return <div role={tone === "error" ? "alert" : "status"} className={`rounded-xl border p-3 text-sm ${colors[tone]}`}>{children}</div>;
}

export function Spinner({ label = "Loading" }: { label?: string }) {
  return <div role="status" className="flex items-center gap-3 py-12 text-sm text-slate-400"><span className="size-5 animate-spin rounded-full border-2 border-slate-700 border-t-cyan-400" /><span>{label}…</span></div>;
}

export function EmptyState({ title, children }: { title: string; children: ReactNode }) {
  return <div className="rounded-xl border border-dashed border-slate-700 px-6 py-12 text-center"><h2 className="font-semibold text-slate-200">{title}</h2><div className="mt-2 text-sm text-slate-400">{children}</div></div>;
}

export function Badge({ value, tone }: { value: string; tone?: "neutral" | "warn" | "good" | "danger" }) {
  const colors = {
    neutral: "bg-slate-700/70 text-slate-200",
    warn: "bg-amber-400/15 text-amber-200",
    good: "bg-emerald-400/15 text-emerald-200",
    danger: "bg-rose-400/15 text-rose-200",
  };
  return <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${colors[tone ?? "neutral"]}`}>{value}</span>;
}
