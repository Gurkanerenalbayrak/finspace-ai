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
} from "lucide-react";
import type { AuthUser } from "../hooks/useAuth";
import { CommandPalette } from "./ui/command-palette";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/forecast", label: "Forecast", icon: TrendingUp },
  { to: "/ar", label: "AR / Tahsilat", icon: FileText },
  { to: "/anomalies", label: "Anomaliler", icon: AlertTriangle },
  { to: "/alerts", label: "Uyarılar", icon: Bell },
  { to: "/ai", label: "AI CFO", icon: Bot },
  { to: "/approvals", label: "Onaylar", icon: CheckSquare },
];

interface Props {
  user: AuthUser;
  onLogout: () => void;
  children: ReactNode;
}

function getInitials(name: string) {
  return name
    .split(" ")
    .map((n) => n[0])
    .join("")
    .toUpperCase()
    .slice(0, 2);
}

export function AppShell({ user, onLogout, children }: Props) {
  const location = useLocation();
  const [cmdOpen, setCmdOpen] = useState(false);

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
    <div className="flex h-screen bg-content overflow-hidden">
      {/* Sidebar */}
      <aside className="w-60 flex-shrink-0 bg-sidebar flex flex-col h-full">
        {/* Logo */}
        <div className="px-5 py-5 flex items-center gap-2.5">
          <div className="w-7 h-7 rounded-lg bg-indigo-500 flex items-center justify-center flex-shrink-0">
            <span className="text-white text-xs font-bold">F</span>
          </div>
          <span className="text-white font-semibold text-sm tracking-tight">Finspace.ai</span>
        </div>

        {/* Search / Command */}
        <div className="px-3 mb-3">
          <button
            onClick={() => setCmdOpen(true)}
            className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg bg-white/5 hover:bg-white/10 transition-colors text-white/50 hover:text-white/70 text-xs"
          >
            <Search className="h-3.5 w-3.5" />
            <span className="flex-1 text-left">Ara...</span>
            <kbd className="hidden sm:inline-flex text-[10px] px-1.5 py-0.5 rounded border border-white/10 bg-white/5">
              ⌘K
            </kbd>
          </button>
        </div>

        {/* Nav */}
        <nav className="flex-1 px-3 space-y-0.5 overflow-y-auto">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `group flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-all duration-150 ${
                  isActive
                    ? "bg-white/10 text-white border-l-2 border-indigo-400 rounded-l-none pl-[10px]"
                    : "text-white/50 hover:bg-white/5 hover:text-white/80 border-l-2 border-transparent rounded-l-none pl-[10px]"
                }`
              }
            >
              {({ isActive }) => (
                <motion.div
                  whileHover={{ x: 1 }}
                  transition={{ duration: 0.1 }}
                  className="flex items-center gap-3 w-full"
                >
                  <Icon className={`h-4 w-4 flex-shrink-0 ${isActive ? "text-indigo-400" : ""}`} />
                  <span className="font-medium">{label}</span>
                </motion.div>
              )}
            </NavLink>
          ))}
        </nav>

        {/* User footer */}
        <div className="px-3 py-4 border-t border-white/10">
          <div className="flex items-center gap-3 px-2">
            <div className="w-7 h-7 rounded-full bg-indigo-500 flex items-center justify-center flex-shrink-0">
              <span className="text-white text-xs font-semibold">{getInitials(user.full_name || user.email)}</span>
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-white text-xs font-medium truncate">{user.full_name}</p>
              <p className="text-white/40 text-[11px] truncate">{user.email}</p>
            </div>
            <button
              onClick={onLogout}
              title="Çıkış yap"
              className="text-white/30 hover:text-white/70 transition-colors p-1 rounded"
            >
              <LogOut className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main content with page transitions */}
      <main className="flex-1 overflow-auto relative">
        <AnimatePresence mode="wait">
          <motion.div
            key={location.pathname}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.18, ease: "easeOut" }}
            className="h-full"
          >
            {children}
          </motion.div>
        </AnimatePresence>
      </main>

      {/* Command Palette */}
      <CommandPalette open={cmdOpen} onClose={() => setCmdOpen(false)} />
    </div>
  );
}
