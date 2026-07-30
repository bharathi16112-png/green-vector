import { BrowserRouter as Router, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AppShell } from "./components/layout/AppShell";
import { OperationsWorkspace } from "./features/ops-center/OperationsWorkspace";
import { MissionWorkspace } from "./features/mission-workspace/MissionWorkspace";
import LoginPage from './features/auth/LoginPage';
import ProtectedRoute from './features/auth/ProtectedRoute';

const queryClient = new QueryClient();

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Router>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/" element={<Navigate to="/ops" replace />} />

          <Route element={<ProtectedRoute />}>
            <Route path="/ops" element={
              <AppShell>
                <OperationsWorkspace />
              </AppShell>
            } />
            <Route path="/ops/missions/:missionId" element={
              <AppShell>
                <MissionWorkspace />
              </AppShell>
            } />
          </Route>
        </Routes>
      </Router>
    </QueryClientProvider>
  );
}

export default App;
