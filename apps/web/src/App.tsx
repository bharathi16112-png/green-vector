import { BrowserRouter as Router, Routes, Route, useNavigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { create } from "zustand";

const queryClient = new QueryClient();

interface AppState {
  hasEntered: boolean;
  enter: () => void;
}

const useAppStore = create<AppState>((set) => ({
  hasEntered: false,
  enter: () => set({ hasEntered: true }),
}));

function LandingPage() {
  const navigate = useNavigate();
  const enter = useAppStore((state) => state.enter);

  const handleEnter = () => {
    enter();
    navigate("/ops");
  };

  return (
    <div className="min-h-screen bg-background flex flex-col items-center justify-center text-foreground p-4">
      <div className="max-w-3xl text-center space-y-8">
        <h1 className="text-5xl font-bold tracking-tight sm:text-6xl text-primary">
          Green Vector Mission Control
        </h1>
        <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
          AI Decision Intelligence for Sustainable Flight Dispatch
        </p>
        <button
          onClick={handleEnter}
          className="inline-flex items-center justify-center rounded-md text-sm font-medium ring-offset-background transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 bg-primary text-primary-foreground hover:bg-primary/90 h-11 px-8 py-2"
        >
          Enter Operations Center
        </button>
      </div>
    </div>
  );
}

function OpsCenter() {
  return (
    <div className="p-8">
      <h2 className="text-3xl font-bold">Operations Center</h2>
      <p className="text-muted-foreground mt-4">Module 02 will be built here.</p>
    </div>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Router>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/ops" element={<OpsCenter />} />
        </Routes>
      </Router>
    </QueryClientProvider>
  );
}

export default App;
