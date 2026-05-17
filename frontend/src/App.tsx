import { Suspense, lazy } from 'react';
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const Home = lazy(() => import('./pages/Home'));
const NewMigration = lazy(() => import('./pages/NewMigration'));
const ExecutionMonitor = lazy(() => import('./pages/ExecutionMonitor'));
const HILReview = lazy(() => import('./pages/HILReview'));
const VerificationResults = lazy(() => import('./pages/VerificationResults'));
const MigrationSummary = lazy(() => import('./pages/MigrationSummary'));

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 2, staleTime: 30000 },
  },
});

function NavBar() {
  return (
    <nav className="border-b bg-white sticky top-0 z-10">
      <div className="max-w-5xl mx-auto px-4 h-14 flex items-center gap-6">
        <NavLink to="/" className="font-bold text-blue-700 text-lg">BI Migrate</NavLink>
        <NavLink to="/migration/new" className={({ isActive }) =>
          `text-sm ${isActive ? 'text-blue-600 font-medium' : 'text-gray-600 hover:text-gray-900'}`}>
          New Migration
        </NavLink>
        <a href="/api/docs" target="_blank" className="text-sm text-gray-500 hover:text-gray-800 ml-auto">
          API Docs
        </a>
      </div>
    </nav>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <NavBar />
        <Suspense fallback={<div className="p-8 text-center text-gray-400">Loading…</div>}>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/migration/new" element={<NewMigration />} />
            <Route path="/migration/:id/execute" element={<ExecutionMonitor />} />
            <Route path="/migration/:id/review" element={<HILReview />} />
            <Route path="/migration/:id/verify" element={<VerificationResults />} />
            <Route path="/migration/:id/summary" element={<MigrationSummary />} />
          </Routes>
        </Suspense>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
