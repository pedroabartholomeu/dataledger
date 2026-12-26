import { useState, type ChangeEvent } from "react";
import { UploadSimple, X } from "@phosphor-icons/react";

import { importRatRows, importVendorRows } from "../api/productivityClient";

interface CsvImportModalProps {
  open: boolean;
  mode: "rat" | "vendor";
  onClose: () => void;
  onImported: (summary: string) => void;
}

function parseSimpleCsv(text: string): { headers: string[]; rows: string[][] } {
  const cleaned = text.replace(/^\uFEFF/, "").trim();
  if (!cleaned) return { headers: [], rows: [] };
  const lines = cleaned.split(/\r?\n/).filter((l) => l.trim().length > 0);
  if (lines.length === 0) return { headers: [], rows: [] };
  const sep = (lines[0].match(/;/g)?.length ?? 0) >= (lines[0].match(/,/g)?.length ?? 0) ? ";" : ",";
  const splitLine = (line: string) =>
    line.split(sep).map((cell) => cell.trim().replace(/^"|"$/g, ""));
  const headers = splitLine(lines[0]);
  const rows = lines.slice(1).map(splitLine);
  return { headers, rows };
}

function guessCol(headers: string[], candidates: string[]): number {
  const lower = headers.map((h) => h.toLowerCase());
  for (const c of candidates) {
    const idx = lower.findIndex((h) => h.includes(c));
    if (idx !== -1) return idx;
  }
  return -1;
}

export function CsvImportModal({ open, mode, onClose, onImported }: CsvImportModalProps) {
  const [headers, setHeaders] = useState<string[]>([]);
  const [rawRows, setRawRows] = useState<string[][]>([]);
  const [nameCol, setNameCol] = useState(0);
  const [secondCol, setSecondCol] = useState(1);
  const [thirdCol, setThirdCol] = useState(-1);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleFile = (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    const reader = new FileReader();
    reader.onload = () => {
      const parsed = parseSimpleCsv(String(reader.result ?? ""));
      if (parsed.headers.length === 0 || parsed.rows.length === 0) {
        setError("El archivo CSV no contiene filas válidas.");
        return;
      }
      setHeaders(parsed.headers);
      setRawRows(parsed.rows);
      setNameCol(Math.max(0, guessCol(parsed.headers, ["nombre", "name", "tratamiento", "proveedor"])));
      setSecondCol(
        Math.max(
          0,
          guessCol(
            parsed.headers,
            mode === "rat" ? ["departamento", "department", "area", "área"] : ["pais", "país", "country"]
          )
        )
      );
      setThirdCol(
        guessCol(
          parsed.headers,
          mode === "rat" ? ["base", "legal"] : ["dpa", "estado", "status"]
        )
      );
    };
    reader.readAsText(file, "utf-8");
  };

  const handleImport = async () => {
    setBusy(true);
    setError(null);
    try {
      const payload = rawRows.map((r) =>
        mode === "rat"
          ? {
              name: r[nameCol] ?? "",
              department: r[secondCol] ?? "",
              legal_basis_code: thirdCol >= 0 ? r[thirdCol] ?? "art_6_1_b" : "art_6_1_b",
            }
          : {
              name: r[nameCol] ?? "",
              country: r[secondCol] ?? "ES",
              dpa_status: thirdCol >= 0 ? r[thirdCol] ?? "missing" : "missing",
            }
      );
      const res =
        mode === "rat"
          ? await importRatRows(payload)
          : await importVendorRows(payload);
      onImported(
        `Importación CSV: ${res.imported_count} creados, ${res.skipped_count} omitidos.`
      );
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo importar el CSV.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center bg-black/45 p-4" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Importador CSV"
        className="w-full max-w-2xl rounded-lg border border-[var(--border)] bg-[var(--surface)] p-5 shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
          <div className="flex items-center gap-2">
            <UploadSimple size={16} />
            <h3 className="font-heading text-sm font-bold text-[var(--text-primary)]">
              {mode === "rat" ? "Importar CSV en RAT Vivo" : "Importar CSV en Proveedores Art. 28"}
            </h3>
          </div>
          <button type="button" onClick={onClose} aria-label="Cerrar" className="cursor-pointer">
            <X size={16} />
          </button>
        </div>

        <div className="mt-3">
          <input type="file" accept=".csv,text/csv" onChange={handleFile} className="text-xs" />
          <p className="mt-1 text-[11px] text-[var(--text-secondary)]">
            Soporta separadores "," o ";", UTF-8 con BOM y autodetección de columnas.
          </p>
        </div>

        {headers.length > 0 && (
          <div className="mt-3 space-y-3">
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-3 text-xs">
              <label>
                <span className="text-[var(--text-secondary)]">Nombre</span>
                <select
                  value={nameCol}
                  onChange={(e) => setNameCol(Number(e.target.value))}
                  className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1"
                >
                  {headers.map((h, i) => (
                    <option key={i} value={i}>{h}</option>
                  ))}
                </select>
              </label>
              <label>
                <span className="text-[var(--text-secondary)]">
                  {mode === "rat" ? "Departamento" : "País (ISO-2)"}
                </span>
                <select
                  value={secondCol}
                  onChange={(e) => setSecondCol(Number(e.target.value))}
                  className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1"
                >
                  {headers.map((h, i) => (
                    <option key={i} value={i}>{h}</option>
                  ))}
                </select>
              </label>
              <label>
                <span className="text-[var(--text-secondary)]">
                  {mode === "rat" ? "Base legal (opc.)" : "Estado DPA (opc.)"}
                </span>
                <select
                  value={thirdCol}
                  onChange={(e) => setThirdCol(Number(e.target.value))}
                  className="mt-1 w-full rounded border border-[var(--border)] bg-[var(--bg)] px-2 py-1"
                >
                  <option value={-1}>Valor por defecto</option>
                  {headers.map((h, i) => (
                    <option key={i} value={i}>{h}</option>
                  ))}
                </select>
              </label>
            </div>

            <div className="max-h-44 overflow-auto rounded border border-[var(--border)] bg-[var(--bg)] text-[11px]">
              <table className="w-full text-left">
                <thead className="sticky top-0 bg-[var(--surface)]">
                  <tr>
                    <th className="px-2 py-1">Nombre</th>
                    <th className="px-2 py-1">{mode === "rat" ? "Departamento" : "País"}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]">
                  {rawRows.slice(0, 6).map((r, i) => (
                    <tr key={i}>
                      <td className="px-2 py-1">{r[nameCol] ?? "-"}</td>
                      <td className="px-2 py-1">{r[secondCol] ?? "-"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {error && <p className="mt-2 text-xs text-[var(--critical)]">{error}</p>}

        <div className="mt-4 flex justify-end gap-2">
          <button type="button" onClick={onClose} className="cursor-pointer rounded border border-[var(--border)] px-3 py-1.5 text-xs">
            Cancelar
          </button>
          <button
            type="button"
            disabled={busy || rawRows.length === 0}
            onClick={() => void handleImport()}
            className="cursor-pointer rounded bg-[var(--text-primary)] px-3 py-1.5 text-xs font-semibold text-[var(--surface)] disabled:opacity-50"
          >
            {busy ? "Importando..." : `Importar ${rawRows.length} fila(s)`}
          </button>
        </div>
      </div>
    </div>
  );
}
