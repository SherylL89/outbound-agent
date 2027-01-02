"use client";

import { useState, useRef } from "react";
import { apiFetch } from "@/lib/api";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Upload } from "lucide-react";

import { parseCSV, type ParsedContact } from "@/lib/contact-csv";

export function ImportCsvDialog({ onImported }: { onImported: () => void }) {
  const [open, setOpen] = useState(false);
  const [parsed, setParsed] = useState<ParsedContact[]>([]);
  const [importing, setImporting] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<string | null>(null);
  const readerRef = useRef<FileReader>(null);

  function handleFile(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    readerRef.current?.abort();
    setParsed([]);
    if (!file) return;
    setError("");
    setResult(null);

    const reader = new FileReader();
    readerRef.current = reader;
    reader.onerror = () => setError("Could not read the selected file.");
    reader.onload = () => {
      try {
        const contacts = parseCSV(String(reader.result));
        if (!contacts.length) {
          setError("No valid rows found. CSV must have 'name' and 'email' columns.");
        }
        setParsed(contacts);
      } catch {
        setError("Invalid CSV. Check the quotation marks and column count.");
      }
    };
    reader.readAsText(file);
  }

  async function handleImport() {
    setImporting(true);
    setError("");
    try {
      const res = await apiFetch<{ count: number }>("/api/pilot/creators/import", {
        method: "POST",
        body: JSON.stringify({ contacts: parsed }),
      });
      setResult(`Imported ${res.count} contacts`);
      setParsed([]);
      onImported();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Import failed");
    } finally {
      setImporting(false);
    }
  }

  function handleClose() {
    readerRef.current?.abort();
    setOpen(false);
    setParsed([]);
    setError("");
    setResult(null);
  }

  return (
    <Dialog open={open} onOpenChange={(o) => (o ? setOpen(true) : handleClose())}>
      <DialogTrigger
        render={
          <button className="inline-flex items-center gap-2 rounded-full border min-h-11 px-4 py-2 text-sm font-medium transition-colors hover:bg-muted" />
        }
      >
        <Upload className="h-4 w-4" />
        Import CSV
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Import Contacts</DialogTitle>
        </DialogHeader>
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground">
            Upload a CSV file with <code className="font-mono text-xs">name</code>,{" "}
            <code className="font-mono text-xs">email</code>, and optional{" "}
            <code className="font-mono text-xs">batch</code> columns.
          </p>

          <input
            disabled={importing}
            type="file"
            accept=".csv"
            onChange={handleFile}
            className="block w-full text-sm file:mr-4 file:rounded-full file:border-0 file:bg-muted file:px-4 file:py-2 file:text-sm file:font-medium"
          />

          {parsed.length > 0 && (
            <div className="rounded-lg border max-h-[200px] overflow-y-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b bg-muted/50">
                    <th className="p-2 text-left font-medium">Name</th>
                    <th className="p-2 text-left font-medium">Email</th>
                    <th className="p-2 text-left font-medium">Batch</th>
                  </tr>
                </thead>
                <tbody>
                  {parsed.slice(0, 10).map((c, i) => (
                    <tr key={i} className="border-b last:border-0">
                      <td className="p-2">{c.name}</td>
                      <td className="p-2 text-muted-foreground">{c.email}</td>
                      <td className="p-2 text-muted-foreground">{c.batch}</td>
                    </tr>
                  ))}
                  {parsed.length > 10 && (
                    <tr>
                      <td colSpan={3} className="p-2 text-center text-muted-foreground">
                        +{parsed.length - 10} more rows
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}

          {error && <p role="alert" className="text-sm text-red-600">{error}</p>}
          {result && <p className="text-sm text-emerald-600">{result}</p>}

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={handleClose}
              className="rounded-lg px-4 py-2 text-sm text-muted-foreground hover:bg-muted"
            >
              {result ? "Done" : "Cancel"}
            </button>
            {parsed.length > 0 && !result && (
              <button
                onClick={handleImport}
                disabled={importing}
                className="primary-action"
              >
                {importing ? "Importing\u2026" : `Import ${parsed.length} Contacts`}
              </button>
            )}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
