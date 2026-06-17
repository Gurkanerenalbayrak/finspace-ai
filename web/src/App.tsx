import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { queryClient } from "./lib/queryClient";
import { useAuth } from "./hooks/useAuth";
import { LoginPage } from "./pages/LoginPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ForecastPage } from "./pages/ForecastPage";
import { ARPage } from "./pages/ARPage";
import { AnomaliesPage } from "./pages/AnomaliesPage";
import { AlertsPage } from "./pages/AlertsPage";
import { AIPage } from "./pages/AIPage";
import { ApprovalsPage } from "./pages/ApprovalsPage";
import { AppShell } from "./components/AppShell";

function AppRoutes() {
  const auth = useAuth();

  if (auth.isAuthenticated && auth.user) {
    return (
      <Routes>
        <Route
          path="/*"
          element={
            <AppShell user={auth.user} onLogout={auth.logout}>
              <Routes>
                <Route path="/" element={<DashboardPage user={auth.user!} />} />
                <Route path="/forecast" element={<ForecastPage user={auth.user!} />} />
                <Route path="/ar" element={<ARPage user={auth.user!} />} />
                <Route path="/anomalies" element={<AnomaliesPage />} />
                <Route path="/alerts" element={<AlertsPage />} />
                <Route path="/ai" element={<AIPage />} />
                <Route path="/approvals" element={<ApprovalsPage />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </AppShell>
          }
        />
        <Route path="/login" element={<Navigate to="/" replace />} />
      </Routes>
    );
  }

  return (
    <Routes>
      <Route path="/login" element={<LoginPage onLogin={auth.login} onRegister={auth.register} />} />
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </QueryClientProvider>
  );
}
