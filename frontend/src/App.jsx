import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./lib/auth";
import Layout from "./components/Layout";

import Login from "./pages/Login";
import Register from "./pages/Register";
import Dashboard from "./pages/Dashboard";
import RevenueHealth from "./pages/RevenueHealth";
import Proposals from "./pages/Proposals";
import ProposalDetail from "./pages/ProposalDetail";
import Invoices from "./pages/Invoices";
import Clients from "./pages/Clients";
import UploadPage from "./pages/UploadPage";
import Settings from "./pages/Settings";

function Protected({ children }) {
  const { user, ready } = useAuth();
  if (!ready) return null;
  if (!user) return <Navigate to="/login" replace />;
  return <Layout>{children}</Layout>;
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/" element={<Protected><Dashboard /></Protected>} />
          <Route path="/revenue-health" element={<Protected><RevenueHealth /></Protected>} />
          <Route path="/proposals" element={<Protected><Proposals /></Protected>} />
          <Route path="/proposals/:id" element={<Protected><ProposalDetail /></Protected>} />
          <Route path="/invoices" element={<Protected><Invoices /></Protected>} />
          <Route path="/clients" element={<Protected><Clients /></Protected>} />
          <Route path="/upload" element={<Protected><UploadPage /></Protected>} />
          <Route path="/settings" element={<Protected><Settings /></Protected>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
