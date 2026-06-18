import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Command } from "cmdk";
import {
  LayoutDashboard,
  TrendingUp,
  FileText,
  AlertTriangle,
  Bell,
  Bot,
  CheckSquare,
  Upload,
  Receipt,
  List,
  User,
} from "lucide-react";

const PAGES = [
  { label: "Dashboard", to: "/", icon: LayoutDashboard },
  { label: "Veri Yükle", to: "/import", icon: Upload },
  { label: "İşlemler", to: "/transactions", icon: List },
  { label: "Faturalar", to: "/invoices", icon: Receipt },
  { label: "Forecast", to: "/forecast", icon: TrendingUp },
  { label: "AR / Tahsilat", to: "/ar", icon: FileText },
  { label: "Anomaliler", to: "/anomalies", icon: AlertTriangle },
  { label: "Uyarılar", to: "/alerts", icon: Bell },
  { label: "AI CFO", to: "/ai", icon: Bot },
  { label: "Onaylar", to: "/approvals", icon: CheckSquare },
  { label: "Profil", to: "/profile", icon: User },
];

interface Props {
  open: boolean;
  onClose: () => void;
}

export function CommandPalette({ open, onClose }: Props) {
  const navigate = useNavigate();
  const [search, setSearch] = useState("");

  /* eslint-disable react-hooks/set-state-in-effect */
  useEffect(() => {
    if (!open) setSearch("");
  }, [open]);
  /* eslint-enable react-hooks/set-state-in-effect */

  const handleSelect = (to: string) => {
    navigate(to);
    onClose();
  };

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center pt-24 px-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-xl bg-white rounded-card border border-slate-200 shadow-xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <Command className="flex flex-col" shouldFilter={true}>
          <div className="flex items-center px-4 border-b border-slate-100">
            <span className="text-slate-400 text-sm mr-2">⌘</span>
            <Command.Input
              value={search}
              onValueChange={setSearch}
              placeholder="Sayfa ara..."
              className="flex-1 h-12 text-sm text-slate-900 placeholder:text-slate-400 outline-none bg-transparent"
            />
            <kbd className="hidden sm:inline-flex h-5 items-center gap-0.5 rounded border border-slate-200 bg-slate-50 px-1.5 text-xs text-slate-500">
              ESC
            </kbd>
          </div>

          <Command.List className="max-h-72 overflow-y-auto py-2">
            <Command.Empty className="py-6 text-center text-sm text-slate-400">
              Sayfa bulunamadı
            </Command.Empty>
            <Command.Group heading="Sayfalar" className="px-2">
              {PAGES.map(({ label, to, icon: Icon }) => (
                <Command.Item
                  key={to}
                  value={label}
                  onSelect={() => handleSelect(to)}
                  className="flex items-center gap-3 px-3 py-2.5 rounded-md text-sm text-slate-700 cursor-pointer aria-selected:bg-indigo-50 aria-selected:text-indigo-700"
                >
                  <Icon className="h-4 w-4 text-slate-400 aria-selected:text-indigo-500" />
                  {label}
                </Command.Item>
              ))}
            </Command.Group>
          </Command.List>
        </Command>
      </div>
    </div>
  );
}
