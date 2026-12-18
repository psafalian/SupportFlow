import { useQuery } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import { api, ensureCsrf } from "./api";
import { Layout } from "./components/Layout";
import { Spinner } from "./components/ui";
import { CreateTicketPage } from "./pages/CreateTicketPage";
import { DashboardPage } from "./pages/DashboardPage";
import { LoginPage } from "./pages/LoginPage";
import { SettingsPage } from "./pages/SettingsPage";
import { TicketDetailPage } from "./pages/TicketDetailPage";
import { TicketInboxPage } from "./pages/TicketInboxPage";
import type { Me, Organization } from "./types";

export default function App() {
  useEffect(() => { void ensureCsrf(); }, []);
  const meQuery = useQuery({
    queryKey: ["me"],
    queryFn: () => api<Me>("/api/auth/me/"),
    retry: false,
  });

  if (meQuery.isLoading) return <main className="mx-auto max-w-lg px-6 pt-32"><Spinner label="Opening your workspace" /></main>;
  if (meQuery.isError || !meQuery.data) return <LoginPage />;
  return <AuthenticatedApp me={meQuery.data} />;
}

function AuthenticatedApp({ me }: { me: Me }) {
  const [selectedSlug, setSelectedSlug] = useState(() => localStorage.getItem("supportflow-org") ?? "");
  const organization = useMemo<Organization | undefined>(
    () => me.organizations.find((item) => item.slug === selectedSlug) ?? me.organizations[0],
    [me.organizations, selectedSlug],
  );

  if (!organization) {
    return <main className="mx-auto max-w-xl p-8"><h1 className="text-2xl font-bold">No workspace access</h1><p className="mt-3 text-slate-400">Ask an organization owner to add your account.</p></main>;
  }

  const selectOrganization = (slug: string) => {
    localStorage.setItem("supportflow-org", slug);
    setSelectedSlug(slug);
  };

  return (
    <Layout me={me} organization={organization} onOrganizationChange={selectOrganization}>
      <Routes>
        <Route path="/" element={<DashboardPage organization={organization} />} />
        <Route path="/tickets" element={<TicketInboxPage organization={organization} />} />
        <Route path="/tickets/new" element={organization.role === "requester" ? <CreateTicketPage organization={organization} /> : <Navigate to="/tickets" replace />} />
        <Route path="/tickets/:ticketId" element={<TicketDetailPage organization={organization} />} />
        <Route path="/settings" element={<SettingsPage organization={organization} />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}

