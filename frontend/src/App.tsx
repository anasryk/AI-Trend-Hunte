import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { LoadingState } from "./components/States";
import AppLayout from "./layouts/AppLayout";

const DashboardPage = lazy(() => import("./pages/DashboardPage"));
const ExplorerPage = lazy(() => import("./pages/ExplorerPage"));
const MethodologyPage = lazy(() => import("./pages/MethodologyPage"));
const OpportunitiesPage = lazy(() => import("./pages/OpportunitiesPage"));
const TopicsPage = lazy(() => import("./pages/TopicsPage"));
const TrendsPage = lazy(() => import("./pages/TrendsPage"));
const CareerPage = lazy(() => import("./pages/CareerPage"));

export default function App() {
  return (
    <Suspense
      fallback={
        <div className="content">
          <LoadingState label="Opening research workspace" />
        </div>
      }
    >
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<DashboardPage />} />
          <Route path="career" element={<CareerPage />} />
          <Route path="explorer" element={<ExplorerPage />} />
          <Route path="topics" element={<TopicsPage />} />
          <Route path="trends" element={<TrendsPage />} />
          <Route path="opportunities" element={<OpportunitiesPage />} />
          <Route path="methodology" element={<MethodologyPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </Suspense>
  );
}
