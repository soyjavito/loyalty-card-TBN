import { useEffect, useState, useRef } from "react";
import { BrowserRouter, Routes, Route, Navigate, useLocation, useNavigate } from "react-router-dom";
import { Toaster } from "./components/ui/sonner";
import "./App.css";

// Pages
import LoginPage from "./pages/LoginPage";
import Dashboard from "./pages/Dashboard";
import ProfilePage from "./pages/ProfilePage";
import BadgesPage from "./pages/BadgesPage";
import MisVisitas from "./pages/MisVisitas";
import MiMembresia from "./pages/MiMembresia";
import Terminos from "./pages/Terminos";
import AdminUsers from "./pages/admin/AdminUsers";
import AdminCheckins from "./pages/admin/AdminCheckins";
import AdminLevels from "./pages/admin/AdminLevels";
import AdminBadges from "./pages/admin/AdminBadges";
import AdminConfig from "./pages/admin/AdminConfig";
import AdminBadgeValidation from "./pages/admin/AdminBadgeValidation";
import AdminQRCheckin from "./pages/admin/AdminQRCheckin";
import AdminDegradation from "./pages/admin/AdminDegradation";
import AdminAnalytics from "./pages/admin/AdminAnalytics";
import AdminStaff from "./pages/admin/AdminStaff";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Auth Context
export const AuthContext = ({ children }) => {
  return children;
};

// Auth Callback Component - Handles Google OAuth redirect
// REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
const AuthCallback = () => {
  const navigate = useNavigate();
  const hasProcessed = useRef(false);

  useEffect(() => {
    if (hasProcessed.current) return;
    hasProcessed.current = true;

    const processAuth = async () => {
      const hash = window.location.hash;
      const sessionIdMatch = hash.match(/session_id=([^&]+)/);
      
      if (sessionIdMatch) {
        const sessionId = sessionIdMatch[1];
        try {
          const response = await fetch(`${API}/auth/session`, {
            method: "GET",
            headers: {
              "X-Session-ID": sessionId,
            },
            credentials: "include",
          });

          if (response.ok) {
            const data = await response.json();
            localStorage.setItem("user", JSON.stringify(data.user));
            localStorage.setItem("session_token", data.session_token);
            navigate("/dashboard", { state: { user: data.user }, replace: true });
          } else {
            navigate("/login", { replace: true });
          }
        } catch (error) {
          console.error("Auth error:", error);
          navigate("/login", { replace: true });
        }
      } else {
        navigate("/login", { replace: true });
      }
    };

    processAuth();
  }, [navigate]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-white">
      <div className="text-center">
        <div className="w-8 h-8 border-2 border-black border-t-transparent rounded-full animate-spin mx-auto mb-4" />
        <p className="text-muted-foreground">Autenticando...</p>
      </div>
    </div>
  );
};

// Protected Route Component
const ProtectedRoute = ({ children, requiredRoles = [] }) => {
  const [isAuthenticated, setIsAuthenticated] = useState(null);
  const [user, setUser] = useState(null);
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    // If user data passed from AuthCallback, skip auth check
    if (location.state?.user) {
      setUser(location.state.user);
      setIsAuthenticated(true);
      return;
    }

    const checkAuth = async () => {
      const storedUser = localStorage.getItem("user");
      const token = localStorage.getItem("session_token");

      if (!storedUser && !token) {
        setIsAuthenticated(false);
        return;
      }

      try {
        const response = await fetch(`${API}/auth/me`, {
          credentials: "include",
          headers: token ? { Authorization: `Bearer ${token}` } : {},
        });

        if (response.ok) {
          const userData = await response.json();
          setUser(userData);
          localStorage.setItem("user", JSON.stringify(userData));
          setIsAuthenticated(true);
        } else {
          localStorage.removeItem("user");
          localStorage.removeItem("session_token");
          setIsAuthenticated(false);
        }
      } catch (error) {
        console.error("Auth check error:", error);
        setIsAuthenticated(false);
      }
    };

    checkAuth();
  }, [location.state]);

  if (isAuthenticated === null) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-white">
        <div className="w-8 h-8 border-2 border-black border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (requiredRoles.length > 0 && !requiredRoles.includes(user?.role)) {
    return <Navigate to="/dashboard" replace />;
  }

  return children;
};

// App Router
function AppRouter() {
  const location = useLocation();

  // Check URL fragment for session_id synchronously during render
  if (location.hash?.includes("session_id=")) {
    return <AuthCallback />;
  }

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <Dashboard />
          </ProtectedRoute>
        }
      />
      <Route
        path="/perfil"
        element={
          <ProtectedRoute>
            <ProfilePage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/badges"
        element={
          <ProtectedRoute>
            <BadgesPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/mis-visitas"
        element={
          <ProtectedRoute>
            <MisVisitas />
          </ProtectedRoute>
        }
      />
      <Route
        path="/mi-membresia"
        element={
          <ProtectedRoute>
            <MiMembresia />
          </ProtectedRoute>
        }
      />
      <Route
        path="/terminos"
        element={
          <ProtectedRoute>
            <Terminos />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/usuarios"
        element={
          <ProtectedRoute requiredRoles={["superadmin", "staff"]}>
            <AdminUsers />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/checkins"
        element={
          <ProtectedRoute requiredRoles={["superadmin", "staff"]}>
            <AdminCheckins />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/niveles"
        element={
          <ProtectedRoute requiredRoles={["superadmin"]}>
            <AdminLevels />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/badges"
        element={
          <ProtectedRoute requiredRoles={["superadmin"]}>
            <AdminBadges />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/validar-badges"
        element={
          <ProtectedRoute requiredRoles={["superadmin", "staff"]}>
            <AdminBadgeValidation />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/qr-checkin"
        element={
          <ProtectedRoute requiredRoles={["superadmin", "staff"]}>
            <AdminQRCheckin />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/degradation"
        element={
          <ProtectedRoute requiredRoles={["superadmin"]}>
            <AdminDegradation />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/config"
        element={
          <ProtectedRoute requiredRoles={["superadmin"]}>
            <AdminConfig />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/analytics"
        element={
          <ProtectedRoute requiredRoles={["superadmin"]}>
            <AdminAnalytics />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/staff"
        element={
          <ProtectedRoute requiredRoles={["superadmin"]}>
            <AdminStaff />
          </ProtectedRoute>
        }
      />
      <Route path="/" element={<Navigate to="/login" replace />} />
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <AppRouter />
        <Toaster position="top-right" />
      </BrowserRouter>
    </div>
  );
}

export default App;
