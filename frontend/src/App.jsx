import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/layout/Layout";
import DashboardPage from "./pages/DashboardPage";
import EligibilityCheckPage from "./pages/EligibilityCheckPage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import SchemeDetailPage from "./pages/SchemeDetailPage";
import SchemesPage from "./pages/SchemesPage";
import ProtectedRoute from "./routes/ProtectedRoute";
import VoiceAssistantPage from "./pages/VoiceAssistantPage";
import ApplicationsPage from "./pages/ApplicationsPage";
import QuickFillPage from "./pages/QuickFillPage";

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <DashboardPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/schemes"
          element={
            <ProtectedRoute>
              <SchemesPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/schemes/:slug"
          element={
            <ProtectedRoute>
              <SchemeDetailPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/schemes/:slug/eligibility"
          element={
            <ProtectedRoute>
              <EligibilityCheckPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/voice"
          element={
            <ProtectedRoute>
              <VoiceAssistantPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/applications"
          element={
            <ProtectedRoute>
              <ApplicationsPage />
            </ProtectedRoute>
          }
        />
        <Route path="/quick-fill/:token" element={<QuickFillPage />} />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </Layout>
  );
}