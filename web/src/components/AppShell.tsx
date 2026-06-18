import { type ReactNode, useState, useEffect } from "react";
import { NavLink, useLocation } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  LayoutDashboard,
  TrendingUp,
  FileText,
  AlertTriangle,
  Bell,
  Bot,
  CheckSquare,
  LogOut,
  Search,
  Bell as BellIcon,
  Upload,
  Receipt,
  List,
} from "lucide-react";
import { Link } from "react-router-dom";
import type { AuthUser } from "../hooks/useAuth";
import { CommandPalette } from "./ui/command-palette";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/import", label: "Veri Yükle", icon: Upload },
  { to: "/transactions", label: "İşlemler", icon: List },
  { to: "/invoices", label: "Faturalar", icon: Receipt },
  { to: "/forecast", label: "Forecast", icon: TrendingUp },
  { to: "/ar", label: "AR / Tahsilat", icon: FileText },
  { to: "/anomalies", label: "Anomaliler", icon: AlertTriangle },
  { to: "/alerts", label: "Uyarılar", icon: Bell },
  { to: "/ai", label: "AI CFO", icon: Bot },
  { to: "/approvals", label: "Onaylar", icon: CheckSquare },
];

const PAGE_TITLES: Record<string, { title: string; subtitle: string }> = {
  "/": { title: "Dashboard", subtitle: "Nakit pozisyonu & finansal özet" },
  "/import": { title: "Veri Yükle", subtitle: "Banka ekstresi veya e-Fatura içe aktar" },
  "/transactions": { title: "İşlemler", subtitle: "Banka işlem geçmişi" },
  "/invoices": { title: "Faturalar", subtitle: "e-Fatura listesi — satış & alış" },
  "/forecast": { title: "Forecast", subtitle: "13 haftalık nakit projeksiyonu" },
  "/ar": { title: "AR / Tahsilat", subtitle: "Açık alacaklar ve tahsilat takibi" },
  "/anomalies": { title: "Anomaliler", subtitle: "Otomatik tespit edilen finansal anomaliler" },
  "/alerts": { title: "Uyarılar", subtitle: "Anomali bildirimleri ve kanal ayarları" },
  "/ai": { title: "AI CFO", subtitle: "Yapay zeka destekli finansal asistan" },
  "/approvals": { title: "Onay Kuyruğu", subtitle: "İnsan onayı gerektiren işlemler" },
  "/profile": { title: "Profil", subtitle: "Hesap bilgileri ve gizlilik ayarları" },
};

interface Props {
  user: AuthUser;
  onLogout: () => void;
  children: ReactNode;
}

function getInitials(name: string) {
  return name.split(" ").map((n) => n[0]).join("").toUpperCase().slice(0, 2);
}

export function AppShell({ user, onLogout, children }: Props) {
  const location = useLocation();
  const [cmdOpen, setCmdOpen] = useState(false);

  const pageInfo = PAGE_TITLES[location.pathname] ?? { title: "Finspace.ai", subtitle: "" };

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setCmdOpen((v) => !v);
      }
      if (e.key === "Escape") setCmdOpen(false);
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);

  return (
    <div className="flex h-screen bg-[#f8fafc] overflow-hidden">
      {/* Sidebar */}
      <aside className="w-[248px] flex-shrink-0 bg-[#0F0F0F] flex flex-col h-full">
        {/* Logo */}
        <div className="flex items-center gap-3 px-[18px] pb-5 pt-5">
          <div className="w-8 h-8 rounded-lg bg-indigo-500 flex items-center justify-center flex-shrink-0">
            <span className="text-white font-extrabold text-base">F</span>
          </div>
          <span className="text-white font-bold text-[17px] tracking-tight">
            Finspace<span className="text-indigo-400">.ai</span>
          </span>
        </div>

        {/* Search */}
        <div className="px-3 mb-2">
          <button
            onClick={() => setCmdOpen(true)}
            className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg bg-white/5 hover:bg-white/10 transition-colors text-white/40 hover:text-white/60 text-xs"
          >
            <Search className="h-3.5 w-3.5" />
            <span className="flex-1 text-left">Ara...</span>
            <kbd className="hidden sm:inline-flex text-[10px] px-1.5 py-0.5 rounded border border-white/10 bg-white/5">⌘K</kbd>
          </button>
        </div>

        {/* Nav */}
        <nav className="flex-1 px-3.5 flex flex-col gap-0.5 overflow-y-auto">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `group flex items-center gap-3 w-full px-3 py-[10px] rounded-[9px] text-sm font-medium cursor-pointer transition-all duration-150 relative ${
                  isActive
                    ? "bg-white/10 text-white"
                    : "text-white/50 hover:text-white/80 hover:bg-white/[0.06]"
                }`
              }
            >
              {({ isActive }) => (
                <>
                  {isActive && (
                    <span className="absolute left-[-14px] top-1/2 -translate-y-1/2 w-[3px] h-[22px] bg-indigo-400 rounded-r-full" />
                  )}
                  <motion.div whileHover={{ x: 1 }} transition={{ duration: 0.1 }} className="flex items-center gap-3 w-full">
                    <Icon className={`h-[18px] w-[18px] flex-shrink-0 ${isActive ? "text-indigo-400" : ""}`} />
                    <span>{label}</span>
                  </motion.div>
                </>
              )}
            </NavLink>
          ))}
        </nav>

        {/* User footer */}
        <div className="border-t border-white/[0.07] pt-3.5 pb-4 mx-3.5">
          <Link to="/profile" className="flex items-center gap-2.5 px-2.5 py-1 rounded-lg hover:bg-white/5 transition-colors group">
            <div className="w-[34px] h-[34px] rounded-full bg-indigo-500 flex items-center justify-center flex-shrink-0">
              <span className="text-white text-[13px] font-semibold">{getInitials(user.full_name || user.email)}</span>
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-white text-[13px] font-semibold truncate">{user.full_name}</p>
              <p className="text-white/40 text-[11px] truncate">{user.email}</p>
            </div>
            <button
              onClick={(e) => { e.preventDefault(); onLogout(); }}
              title="Çıkış yap"
              className="text-[#71717a] hover:text-white/70 transition-colors p-1 rounded flex"
            >
              <LogOut className="h-[17px] w-[17px]" />
            </button>
          </Link>
        </div>
      </aside>

      {/* Main */}
      <main className="flex-1 overflow-auto flex flex-col">
        {/* Sticky header */}
        <header className="sticky top-0 z-20 bg-[#f8fafc]/85 backdrop-blur-sm border-b border-slate-200/80 px-8 py-5 flex items-center justify-between flex-shrink-0">
          <div>
            <h1 className="text-[22px] font-bold tracking-tight text-slate-900 leading-none">{pageInfo.title}</h1>
            {pageInfo.subtitle && (
              <p className="text-[13px] text-slate-500 mt-1">{pageInfo.subtitle}</p>
            )}
          </div>
          <div className="flex items-center gap-3">
            <button className="w-8 h-8 rounded-lg bg-white border border-slate-200 flex items-center justify-center text-slate-400 hover:text-slate-600 transition-colors shadow-sm">
              <BellIcon className="h-4 w-4" />
            </button>
          </div>
        </header>

        {/* Page content */}
        <div className="flex-1 overflow-auto">
          <AnimatePresence mode="wait">
            <motion.div
              key={location.pathname}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              transition={{ duration: 0.18, ease: "easeOut" }}
            >
              {children}
            </motion.div>
          </AnimatePresence>
        </div>
      </main>

      <CommandPalette open={cmdOpen} onClose={() => setCmdOpen(false)} />
    </div>
  );
}
