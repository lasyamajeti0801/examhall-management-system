import React, { useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, QrCode, XCircle } from "lucide-react";
import { api } from "@/services/api";
import { Button, Card, Input } from "@/components/ui";

export function VerifyTicketPublicPage() {
  const [ticketNumber, setTicketNumber] = useState("");
  const [qrToken, setQrToken] = useState("");
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const checkTicket = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const { data } = await api.post("/verification/public-check/", {
        ticket_number: ticketNumber,
        qr_token: qrToken,
      });
      setResult(data);
    } catch {
      setResult({ valid: false, message: "Verification request failed." });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 px-4 py-14 dark:bg-slate-950">
      <div className="mx-auto max-w-lg space-y-6">
        <div className="text-center">
          <QrCode className="mx-auto h-10 w-10 text-blue-900 dark:text-indigo-400" />
          <h1 className="mt-2 text-2xl font-bold">Hall Ticket Authenticity Verification</h1>
          <p className="text-sm text-slate-500">Verify an issued ExamSphere digital hall ticket without exposing private student PII.</p>
        </div>
        <Card className="p-6">
          <form onSubmit={checkTicket} className="space-y-4">
            <Input
              label="Hall Ticket Number"
              value={ticketNumber}
              onChange={(e) => setTicketNumber(e.target.value)}
              placeholder="e.g. HT-ESE-2026-A1B2C3D4"
            />
            <Input
              label="Or Signed QR Token"
              value={qrToken}
              onChange={(e) => setQrToken(e.target.value)}
              placeholder="Paste opaque QR token string"
            />
            <Button type="submit" loading={loading} className="w-full">Verify Hall Ticket</Button>
          </form>

          {result && (
            <div className={`mt-5 rounded-xl border p-4 ${result.valid ? "border-emerald-200 bg-emerald-50 text-emerald-900" : "border-rose-200 bg-rose-50 text-rose-900"}`}>
              <div className="flex items-center gap-2 font-bold">
                {result.valid ? <CheckCircle2 className="h-5 w-5 text-emerald-600" /> : <XCircle className="h-5 w-5 text-rose-600" />}
                {result.message}
              </div>
              {result.ticket_number && (
                <div className="mt-2 text-xs space-y-1">
                  <p>Ticket: <strong>{result.ticket_number}</strong></p>
                  <p>Institution: <strong>{result.institution}</strong></p>
                  <p>Examination: <strong>{result.examination}</strong></p>
                  <p>Status: <strong>{result.status}</strong></p>
                </div>
              )}
            </div>
          )}
        </Card>
        <Link to="/login" className="block text-center text-sm text-indigo-600 hover:underline">Sign in to ExamSphere</Link>
      </div>
    </div>
  );
}
