import { Upload } from "lucide-react";
import { Button } from "../ui/button";

export function EmptyDashboard() {
  return (
    <div className="flex flex-col items-center justify-center py-20 px-4 text-center">
      <div className="w-16 h-16 rounded-2xl bg-indigo-50 flex items-center justify-center mb-5">
        <Upload className="h-7 w-7 text-indigo-400" />
      </div>
      <h3 className="text-lg font-semibold text-slate-900 mb-2">Henüz veri yok</h3>
      <p className="text-sm text-slate-500 max-w-xs leading-relaxed mb-6">
        Banka ekstresi veya e-Fatura yükleyerek nakit akışınızı görselleştirmeye başlayın.
      </p>
      <Button disabled variant="secondary" className="gap-2">
        <Upload className="h-4 w-4" />
        Veri İçe Aktar
      </Button>
      <p className="text-xs text-slate-400 mt-3">API entegrasyonu yakında</p>
    </div>
  );
}
