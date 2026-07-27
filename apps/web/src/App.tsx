import { BrowserRouter as Router, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AppShell } from "./components/layout/AppShell";
import { OperationsWorkspace } from "./features/ops-center/OperationsWorkspace";

const queryClient = new QueryClient();

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Router>
        <Routes>
          <Route path="/" element={<Navigate to="/ops" replace />} />
          <Route path="/ops" element={
            <AppShell>
              <OperationsWorkspace />
            </AppShell>
          } />
        </Routes>
      </Router>
    </QueryClientProvider>
  );
}

export default App;
