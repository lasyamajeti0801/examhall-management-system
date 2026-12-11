import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";
import { Badge, Card } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function AuditLogsPage() {
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  const { data, isLoading } = useQuery({
    queryKey: ["audit-logs", page, search],
    queryFn: async () => (await api.get(`/audit-logs/?page=${page}&search=${encodeURIComponent(search)}`)).data,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Security & Administrative Audit Logs</h1>
        <p className="text-sm text-slate-500">Immutable trail of authentication, optimization runs, overrides, and approvals</p>
      </div>
      <Card className="p-5">
        <DataTable
          loading={isLoading}
          data={data?.results || []}
          totalCount={data?.count || 0}
          page={page}
          onPageChange={setPage}
          search={search}
          onSearchChange={(v) => { setSearch(v); setPage(1); }}
          searchPlaceholder="Search action, actor, resource..."
          columns={[
            { key: "ts", header: "Timestamp", render: (r: any) => <span className="font-mono text-xs">{new Date(r.created_at).toLocaleString()}</span> },
            { key: "act", header: "Action", render: (r: any) => <Badge tone="indigo">{r.action}</Badge> },
            { key: "res", header: "Resource", render: (r: any) => `${r.resource_type} (${r.resource_id?.slice(0, 8) || "-"})` },
            { key: "actor", header: "Actor", render: (r: any) => r.actor_email || "System" },
            { key: "ip", header: "IP Address", render: (r: any) => r.ip_address || "-" },
          ]}
        />
      </Card>
    </div>
  );
}
