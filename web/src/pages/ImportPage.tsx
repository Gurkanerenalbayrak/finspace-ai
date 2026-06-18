import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Upload, FileText, AlertCircle, CheckCircle, Loader2, X } from "lucide-react";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Badge } from "../components/ui/badge";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "../components/ui/tabs";
import { useUploadFile } from "../hooks/useImports";
import type { TransactionSource } from "../lib/apiTypes";

const BANK_FORMATS = [
  { value: "garanti_csv", label: "Garanti BBVA" },
  { value: "isbank_csv", label: "İş Bankası" },
  { value: "yapikredi_xlsx", label: "Yapı Kredi" },
];

function DropZone({
  onFile,
  accept,
  hint,
}: {
  onFile: (f: File) => void;
  accept: string;
  hint: string;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const f = e.dataTransfer.files[0];
    if (f) onFile(f);
  };

  return (
    <div
      className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-colors ${
        dragging
          ? "border-indigo-400 bg-indigo-50/50"
          : "border-slate-200 hover:border-indigo-300 hover:bg-slate-50"
      }`}
      onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      onClick={() => inputRef.current?.click()}
    >
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        className="hidden"
        onChange={(e) => { const f = e.target.files?.[0]; if (f) onFile(f); }}
      />
      <Upload className="h-8 w-8 text-indigo-400 mx-auto mb-3" />
      <p className="text-sm font-medium text-slate-700 mb-1">
        Dosyayı sürükleyin veya tıklayın
      </p>
      <p className="text-xs text-slate-400">{hint}</p>
    </div>
  );
}

export function ImportPage() {
  const navigate = useNavigate();
  const upload = useUploadFile();

  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [efaturaFile, setEfaturaFile] = useState<File | null>(null);
  const [result, setResult] = useState<{ row_count: number | null; error_count: number | null; errors: Record<string, unknown>[] | null } | null>(null);

  const handleUpload = async (file: File, source: TransactionSource) => {
    setResult(null);
    try {
      const batch = await upload.mutateAsync({ file, source });
      setResult({
        row_count: batch.row_count,
        error_count: batch.error_count,
        errors: batch.errors,
      });
      toast.success("Dosya yüklendi — arka planda işleniyor");
      setTimeout(() => navigate("/"), 3000);
    } catch {
      toast.error("Yükleme başarısız, tekrar deneyin");
    }
  };

  return (
    <div className="px-8 py-7 max-w-[860px] space-y-6">
      <Tabs defaultValue="bank">
        <TabsList>
          <TabsTrigger value="bank">Banka Ekstresi</TabsTrigger>
          <TabsTrigger value="efatura">e-Fatura</TabsTrigger>
        </TabsList>

        {/* ── Banka Ekstresi ── */}
        <TabsContent value="bank">
          <Card>
            <CardHeader>
              <CardTitle>Banka Ekstresi Yükle</CardTitle>
              <CardDescription>CSV veya XLSX formatında banka ekstresi yükleyin. Desteklenen bankalar: Garanti BBVA, İş Bankası, Yapı Kredi.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              {/* Format bilgisi */}
              <div className="flex flex-wrap gap-2">
                {BANK_FORMATS.map((f) => (
                  <Badge key={f.value} variant="secondary" className="text-xs">{f.label}</Badge>
                ))}
              </div>

              {csvFile ? (
                <div className="flex items-center gap-3 bg-indigo-50 border border-indigo-200 rounded-xl px-4 py-3">
                  <FileText className="h-5 w-5 text-indigo-500 flex-shrink-0" />
                  <span className="text-sm font-medium text-slate-700 flex-1 truncate">{csvFile.name}</span>
                  <span className="text-xs text-slate-400">{(csvFile.size / 1024).toFixed(1)} KB</span>
                  <button
                    className="text-slate-400 hover:text-slate-600"
                    onClick={() => setCsvFile(null)}
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
              ) : (
                <DropZone
                  onFile={setCsvFile}
                  accept=".csv,.xlsx,.xls"
                  hint="CSV, XLSX — max 20 MB"
                />
              )}

              <Button
                className="w-full gap-2"
                disabled={!csvFile || upload.isPending}
                onClick={() => csvFile && handleUpload(csvFile, "bank_csv")}
              >
                {upload.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
                {upload.isPending ? "Yükleniyor..." : "Yükle"}
              </Button>
            </CardContent>
          </Card>
        </TabsContent>

        {/* ── e-Fatura ── */}
        <TabsContent value="efatura">
          <Card>
            <CardHeader>
              <CardTitle>e-Fatura Yükle</CardTitle>
              <CardDescription>GİB UBL-TR 1.2 formatında XML veya birden fazla fatura içeren ZIP dosyası yükleyin.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-5">
              {efaturaFile ? (
                <div className="flex items-center gap-3 bg-indigo-50 border border-indigo-200 rounded-xl px-4 py-3">
                  <FileText className="h-5 w-5 text-indigo-500 flex-shrink-0" />
                  <span className="text-sm font-medium text-slate-700 flex-1 truncate">{efaturaFile.name}</span>
                  <span className="text-xs text-slate-400">{(efaturaFile.size / 1024).toFixed(1)} KB</span>
                  <button
                    className="text-slate-400 hover:text-slate-600"
                    onClick={() => setEfaturaFile(null)}
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
              ) : (
                <DropZone
                  onFile={setEfaturaFile}
                  accept=".xml,.zip"
                  hint="XML veya ZIP — max 20 MB"
                />
              )}

              <Button
                className="w-full gap-2"
                disabled={!efaturaFile || upload.isPending}
                onClick={() => efaturaFile && handleUpload(efaturaFile, "efatura")}
              >
                {upload.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
                {upload.isPending ? "Yükleniyor..." : "Yükle"}
              </Button>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Sonuç */}
      {result && (
        <Card>
          <CardContent className="pt-5">
            {result.error_count === 0 || !result.error_count ? (
              <div className="flex items-center gap-3 text-emerald-700">
                <CheckCircle className="h-5 w-5 flex-shrink-0" />
                <div>
                  <p className="font-semibold text-sm">Yükleme başarılı</p>
                  {result.row_count !== null && (
                    <p className="text-xs text-slate-500 mt-0.5">
                      {result.row_count} satır işleniyor — arka planda tamamlanacak
                    </p>
                  )}
                  <p className="text-xs text-slate-400 mt-1">Dashboard'a yönlendiriliyorsunuz...</p>
                </div>
              </div>
            ) : (
              <div>
                <div className="flex items-center gap-2 text-amber-700 mb-3">
                  <AlertCircle className="h-5 w-5" />
                  <p className="font-semibold text-sm">
                    {result.row_count ?? 0} satır işlendi, {result.error_count} satırda hata
                  </p>
                </div>
                {result.errors && result.errors.length > 0 && (
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="border-b border-slate-100">
                          <th className="text-left py-2 px-3 text-slate-500 font-medium">Tür</th>
                          <th className="text-left py-2 px-3 text-slate-500 font-medium">Mesaj</th>
                        </tr>
                      </thead>
                      <tbody>
                        {result.errors.slice(0, 10).map((e, i) => (
                          <tr key={i} className="border-b border-slate-50">
                            <td className="py-2 px-3 font-mono text-amber-600">{String(e.type ?? "error")}</td>
                            <td className="py-2 px-3 text-slate-600">{String(e.message ?? e.msg ?? "")}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
