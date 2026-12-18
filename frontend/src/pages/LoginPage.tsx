import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { api, ensureCsrf } from "../api";
import { Alert, Button, Card, Field, Input } from "../components/ui";

export function LoginPage() {
  const client = useQueryClient();
  const [email, setEmail] = useState("acme.agent@example.com");
  const [password, setPassword] = useState("SupportFlow!Demo1");
  const login = useMutation({
    mutationFn: async () => {
      await ensureCsrf();
      return api("/api/auth/login/", { method: "POST", body: JSON.stringify({ email, password }) });
    },
    onSuccess: () => void client.invalidateQueries({ queryKey: ["me"] }),
  });
  const submit = (event: FormEvent) => { event.preventDefault(); login.mutate(); };

  return (
    <main className="grid min-h-screen place-items-center px-4 py-12">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center"><div className="mx-auto grid size-14 place-items-center rounded-2xl bg-cyan-400 text-2xl font-black text-slate-950">S</div><h1 className="mt-4 text-3xl font-bold tracking-tight">Welcome to SupportFlow</h1><p className="mt-2 text-slate-400">A calm place for customer conversations.</p></div>
        <Card>
          <form className="grid gap-5" onSubmit={submit}>
            {login.isError && <Alert>{login.error.message}</Alert>}
            <Field label="Email"><Input type="email" autoComplete="username" required value={email} onChange={(event) => setEmail(event.target.value)} /></Field>
            <Field label="Password"><Input type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} /></Field>
            <Button disabled={login.isPending} type="submit">{login.isPending ? "Signing in…" : "Sign in"}</Button>
          </form>
        </Card>
        <p className="mt-4 text-center text-xs text-slate-500">Demo credentials are pre-filled. All dates are shown in UTC.</p>
      </div>
    </main>
  );
}

