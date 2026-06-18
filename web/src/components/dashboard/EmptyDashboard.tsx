import { Link } from "react-router-dom";
import { Upload } from "lucide-react";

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
      <Link
        to="/import"
        className="inline-flex items-center gap-2 h-9 px-4 bg-indigo-500 hover:bg-indigo-600 text-white text-sm font-medium rounded-lg transition-all duration-150 active:scale-[0.98]"
      >
        <Upload className="h-4 w-4" />
        Veri İçe Aktar
      </Link>
    </div>
  );
}
