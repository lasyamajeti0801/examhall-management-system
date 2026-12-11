import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Building2, MapPin, Plus } from "lucide-react";
import { api } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import { Badge, Button, Card, Input, Modal, Select } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function InstitutionsPage() {
  const { user } = useAuth();
  const { toast } = useToast();
  const qc = useQueryClient();
  const [instModal, setInstModal] = useState(false);
  const [campusModal, setCampusModal] = useState(false);
  const [instForm, setInstForm] = useState({ name: "", code: "", email: "", phone: "", address: "" });
  const [campusForm, setCampusForm] = useState({ institution: "", name: "", code: "", city: "", address: "" });

  const { data: instData, isLoading: loadingInst } = useQuery({
    queryKey: ["institutions"],
    queryFn: async () => (await api.get("/institutions/?page_size=50")).data,
  });
  const { data: campusData, isLoading: loadingCamp } = useQuery({
    queryKey: ["campuses"],
    queryFn: async () => (await api.get("/campuses/?page_size=50")).data,
  });

  const createInst = useMutation({
    mutationFn: (payload: any) => api.post("/institutions/", payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["institutions"] });
      setInstModal(false);
      toast("Institution created", "success");
    },
    onError: (e: any) => toast(e.response?.data?.message || "Failed to create institution", "error"),
  });

  const createCampus = useMutation({
    mutationFn: (payload: any) => api.post("/campuses/", payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["campuses"] });
      setCampusModal(false);
      toast("Campus created", "success");
    },
    onError: (e: any) => toast(e.response?.data?.message || "Failed to create campus", "error"),
  });

  const institutions = instData?.results || [];
  const campuses = campusData?.results || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Institutions & Campuses</h1>
          <p className="text-sm text-slate-500">Multi-tenant institutional configuration and campus topology</p>
        </div>
        <div className="flex gap-2">
          {user?.role === "SUPER_ADMIN" && (
            <Button onClick={() => setInstModal(true)}>
              <Plus className="h-4 w-4" /> Add Institution
            </Button>
          )}
          <Button
            variant="secondary"
            onClick={() => {
              setCampusForm((f) => ({ ...f, institution: institutions[0]?.id || user?.institution || "" }));
              setCampusModal(true);
            }}
          >
            <MapPin className="h-4 w-4" /> Add Campus
          </Button>
        </div>
      </div>

      <Card className="p-5">
        <h2 className="text-base font-bold mb-4 flex items-center gap-2">
          <Building2 className="h-4 w-4 text-indigo-600" /> Institutions
        </h2>
        <DataTable
          loading={loadingInst}
          data={institutions}
          columns={[
            { key: "code", header: "Code", render: (r: any) => <span className="font-mono font-semibold">{r.code}</span> },
            { key: "name", header: "Name", render: (r: any) => r.name },
            { key: "email", header: "Email", render: (r: any) => r.email || "-" },
            { key: "campuses", header: "Campuses", render: (r: any) => r.campuses_count },
            { key: "status", header: "Status", render: (r: any) => <Badge tone={r.is_active ? "success" : "danger"}>{r.is_active ? "Active" : "Inactive"}</Badge> },
          ]}
        />
      </Card>

      <Card className="p-5">
        <h2 className="text-base font-bold mb-4 flex items-center gap-2">
          <MapPin className="h-4 w-4 text-indigo-600" /> Campuses
        </h2>
        <DataTable
          loading={loadingCamp}
          data={campuses}
          columns={[
            { key: "code", header: "Code", render: (r: any) => <span className="font-mono font-semibold">{r.code}</span> },
            { key: "name", header: "Campus Name", render: (r: any) => r.name },
            { key: "inst", header: "Institution", render: (r: any) => r.institution_name },
            { key: "city", header: "City", render: (r: any) => r.city || "-" },
            { key: "status", header: "Status", render: (r: any) => <Badge tone={r.is_active ? "success" : "neutral"}>{r.is_active ? "Active" : "Inactive"}</Badge> },
          ]}
        />
      </Card>

      <Modal open={instModal} onClose={() => setInstModal(false)} title="Create Institution">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            createInst.mutate(instForm);
          }}
          className="space-y-3"
        >
          <Input label="Institution Name" required value={instForm.name} onChange={(e) => setInstForm({ ...instForm, name: e.target.value })} />
          <Input label="Institution Code" required value={instForm.code} onChange={(e) => setInstForm({ ...instForm, code: e.target.value })} />
          <Input label="Email" type="email" value={instForm.email} onChange={(e) => setInstForm({ ...instForm, email: e.target.value })} />
          <Input label="Phone" value={instForm.phone} onChange={(e) => setInstForm({ ...instForm, phone: e.target.value })} />
          <Input label="Address" value={instForm.address} onChange={(e) => setInstForm({ ...instForm, address: e.target.value })} />
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setInstModal(false)}>Cancel</Button>
            <Button type="submit" loading={createInst.isPending}>Create</Button>
          </div>
        </form>
      </Modal>

      <Modal open={campusModal} onClose={() => setCampusModal(false)} title="Add Campus">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            createCampus.mutate(campusForm);
          }}
          className="space-y-3"
        >
          {institutions.length > 0 && (
            <Select
              label="Institution"
              value={campusForm.institution}
              onChange={(e) => setCampusForm({ ...campusForm, institution: e.target.value })}
              options={institutions.map((i: any) => ({ value: i.id, label: i.name }))}
            />
          )}
          <Input label="Campus Name" required value={campusForm.name} onChange={(e) => setCampusForm({ ...campusForm, name: e.target.value })} />
          <Input label="Campus Code" required value={campusForm.code} onChange={(e) => setCampusForm({ ...campusForm, code: e.target.value })} />
          <Input label="City" value={campusForm.city} onChange={(e) => setCampusForm({ ...campusForm, city: e.target.value })} />
          <Input label="Address" value={campusForm.address} onChange={(e) => setCampusForm({ ...campusForm, address: e.target.value })} />
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setCampusModal(false)}>Cancel</Button>
            <Button type="submit" loading={createCampus.isPending}>Create</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
