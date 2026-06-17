import { type ReactNode } from "react";
import { Text } from "@tremor/react";
import type { AuthUser } from "../hooks/useAuth";

interface Props {
  user: AuthUser;
  onLogout: () => void;
  children: ReactNode;
}

export function AppShell({ user, onLogout, children }: Props) {
  return (
    <div className="flex h-screen bg-gray-50">
      {/* Sidebar */}
      <aside className="w-56 bg-white border-r border-gray-200 flex flex-col">
        <div className="px-4 py-5 border-b border-gray-100">
          <span className="font-bold text-lg text-blue-700">Finspace.ai</span>
        </div>
        <nav className="flex-1 px-3 py-4 space-y-1">
          <a
            href="/"
            className="flex items-center px-3 py-2 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-100"
          >
            Dashboard
          </a>
          <a
            href="/forecast"
            className="flex items-center px-3 py-2 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-100"
          >
            Forecast
          </a>
          <a
            href="/ar"
            className="flex items-center px-3 py-2 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-100"
          >
            AR / Tahsilat
          </a>
          <a
            href="/anomalies"
            className="flex items-center px-3 py-2 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-100"
          >
            Anomaliler
          </a>
          <a
            href="/alerts"
            className="flex items-center px-3 py-2 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-100"
          >
            Uyarılar
          </a>
          <a
            href="/ai"
            className="flex items-center px-3 py-2 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-100"
          >
            AI CFO
          </a>
          <a
            href="/approvals"
            className="flex items-center px-3 py-2 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-100"
          >
            Onaylar
          </a>
        </nav>
        <div className="px-4 py-3 border-t border-gray-100">
          <Text className="text-xs text-gray-500 truncate">{user.email}</Text>
          <button
            onClick={onLogout}
            className="mt-1 text-xs text-red-500 hover:underline"
          >
            Çıkış yap
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-auto">{children}</main>
    </div>
  );
}
