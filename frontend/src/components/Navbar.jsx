import { useState, useEffect } from "react";
import { Link, useNavigate, useLocation } from "react-router-dom";
import { Button } from "./ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "./ui/dropdown-menu";
import { Avatar, AvatarFallback, AvatarImage } from "./ui/avatar";
import { 
  Dumbbell, 
  Bell, 
  User, 
  LogOut, 
  Settings, 
  Award,
  Users,
  CheckSquare,
  Layers,
  LayoutDashboard,
  QrCode,
  TrendingDown
} from "lucide-react";
import { toast } from "sonner";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function Navbar() {
  const navigate = useNavigate();
  const location = useLocation();
  const [user, setUser] = useState(null);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    const storedUser = localStorage.getItem("user");
    if (storedUser) {
      setUser(JSON.parse(storedUser));
    }
    fetchNotifications();
  }, []);

  const fetchNotifications = async () => {
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/notifications`, {
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (response.ok) {
        const data = await response.json();
        setNotifications(data);
        setUnreadCount(data.filter((n) => !n.leido).length);
      }
    } catch (error) {
      console.error("Error fetching notifications:", error);
    }
  };

  const handleLogout = async () => {
    const token = localStorage.getItem("session_token");
    try {
      await fetch(`${API}/auth/logout`, {
        method: "POST",
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
    } catch (error) {
      console.error("Logout error:", error);
    }
    localStorage.removeItem("user");
    localStorage.removeItem("session_token");
    toast.success("Sesión cerrada");
    navigate("/login");
  };

  const markAllRead = async () => {
    const token = localStorage.getItem("session_token");
    try {
      await fetch(`${API}/notifications/read-all`, {
        method: "PUT",
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      setNotifications(notifications.map((n) => ({ ...n, leido: true })));
      setUnreadCount(0);
    } catch (error) {
      console.error("Error marking notifications read:", error);
    }
  };

  const isAdmin = user?.role && ["admin", "gerencia", "recepcion"].includes(user.role);
  const isAdminPage = location.pathname.startsWith("/admin");

  const getInitials = (nombre, apellido) => {
    return `${nombre?.[0] || ""}${apellido?.[0] || ""}`.toUpperCase() || "U";
  };

  return (
    <nav className="sticky top-0 z-50 w-full bg-white border-b border-border">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          {/* Logo */}
          <Link to="/dashboard" className="flex items-center gap-2" data-testid="nav-logo">
            <div className="w-8 h-8 bg-black rounded-full flex items-center justify-center">
              <Dumbbell className="w-4 h-4 text-white" />
            </div>
            <span className="font-bold font-['Syne'] hidden sm:block">THE BALANCE NATION</span>
          </Link>

          {/* Navigation links */}
          <div className="hidden md:flex items-center gap-1">
            <Link to="/dashboard">
              <Button
                variant={location.pathname === "/dashboard" ? "secondary" : "ghost"}
                size="sm"
                className="rounded-full"
                data-testid="nav-dashboard"
              >
                <LayoutDashboard className="w-4 h-4 mr-2" />
                Dashboard
              </Button>
            </Link>
            {/* Mis Logros solo para alumnos */}
            {!isAdmin && (
              <Link to="/badges">
                <Button
                  variant={location.pathname === "/badges" ? "secondary" : "ghost"}
                  size="sm"
                  className="rounded-full"
                  data-testid="nav-badges"
                >
                  <Award className="w-4 h-4 mr-2" />
                  Mis Logros
                </Button>
              </Link>
            )}
            
            {isAdmin && (
              <>
                <div className="w-px h-6 bg-border mx-2" />
                <Link to="/admin/checkins">
                  <Button
                    variant={location.pathname === "/admin/checkins" ? "secondary" : "ghost"}
                    size="sm"
                    className="rounded-full"
                    data-testid="nav-admin-checkins"
                  >
                    <CheckSquare className="w-4 h-4 mr-2" />
                    Check-ins
                  </Button>
                </Link>
                <Link to="/admin/qr-checkin">
                  <Button
                    variant={location.pathname === "/admin/qr-checkin" ? "secondary" : "ghost"}
                    size="sm"
                    className="rounded-full"
                    data-testid="nav-qr-checkin"
                  >
                    <QrCode className="w-4 h-4 mr-2" />
                    QR
                  </Button>
                </Link>
                <Link to="/admin/usuarios">
                  <Button
                    variant={location.pathname === "/admin/usuarios" ? "secondary" : "ghost"}
                    size="sm"
                    className="rounded-full"
                    data-testid="nav-admin-users"
                  >
                    <Users className="w-4 h-4 mr-2" />
                    Alumnos
                  </Button>
                </Link>
                <Link to="/admin/validar-badges">
                  <Button
                    variant={location.pathname === "/admin/validar-badges" ? "secondary" : "ghost"}
                    size="sm"
                    className="rounded-full"
                    data-testid="nav-validate-badges"
                  >
                    <Award className="w-4 h-4 mr-2" />
                    Validar Badges
                  </Button>
                </Link>
                {["admin", "gerencia"].includes(user?.role) && (
                  <>
                    <Link to="/admin/degradation">
                      <Button
                        variant={location.pathname === "/admin/degradation" ? "secondary" : "ghost"}
                        size="sm"
                        className="rounded-full"
                        data-testid="nav-degradation"
                      >
                        <TrendingDown className="w-4 h-4 mr-2" />
                        Niveles
                      </Button>
                    </Link>
                    <Link to="/admin/config">
                      <Button
                        variant={location.pathname.startsWith("/admin/config") || location.pathname.startsWith("/admin/niveles") || location.pathname.startsWith("/admin/badges") ? "secondary" : "ghost"}
                        size="sm"
                        className="rounded-full"
                        data-testid="nav-admin-config"
                      >
                        <Settings className="w-4 h-4 mr-2" />
                        Config
                      </Button>
                    </Link>
                  </>
                )}
              </>
            )}
          </div>

          {/* Right side */}
          <div className="flex items-center gap-2">
            {/* Notifications */}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="icon" className="relative rounded-full" data-testid="notifications-btn">
                  <Bell className="w-5 h-5" />
                  {unreadCount > 0 && (
                    <span className="absolute -top-1 -right-1 w-5 h-5 bg-black text-white text-xs rounded-full flex items-center justify-center">
                      {unreadCount}
                    </span>
                  )}
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-80">
                <div className="flex items-center justify-between p-2">
                  <span className="font-semibold">Notificaciones</span>
                  {unreadCount > 0 && (
                    <Button variant="ghost" size="sm" onClick={markAllRead}>
                      Marcar leídas
                    </Button>
                  )}
                </div>
                <DropdownMenuSeparator />
                {notifications.length === 0 ? (
                  <div className="p-4 text-center text-muted-foreground">
                    No hay notificaciones
                  </div>
                ) : (
                  <div className="max-h-80 overflow-y-auto">
                    {notifications.slice(0, 5).map((notif) => (
                      <div
                        key={notif.notification_id}
                        className={`p-3 border-b last:border-0 ${!notif.leido ? "bg-muted/50" : ""}`}
                      >
                        <p className="text-sm">{notif.mensaje}</p>
                        <p className="text-xs text-muted-foreground mt-1">
                          {new Date(notif.created_at).toLocaleDateString("es-MX")}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </DropdownMenuContent>
            </DropdownMenu>

            {/* User menu */}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="icon" className="rounded-full" data-testid="user-menu-btn">
                  <Avatar className="w-8 h-8">
                    <AvatarImage src={user?.picture} />
                    <AvatarFallback className="bg-black text-white text-sm">
                      {getInitials(user?.nombre, user?.apellido)}
                    </AvatarFallback>
                  </Avatar>
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-56">
                <div className="p-2">
                  <p className="font-medium">{user?.nombre} {user?.apellido}</p>
                  <p className="text-xs text-muted-foreground">{user?.email}</p>
                  <p className="text-xs text-muted-foreground mt-1">
                    {user?.role === "admin" ? "Administrador" : 
                     user?.role === "gerencia" ? "Gerencia" :
                     user?.role === "recepcion" ? "Recepción" : "Alumno"}
                  </p>
                </div>
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={() => navigate("/perfil")} data-testid="menu-profile">
                  <User className="w-4 h-4 mr-2" />
                  Mi Perfil
                </DropdownMenuItem>
                {/* Mis Logros solo para alumnos */}
                {!isAdmin && (
                  <DropdownMenuItem onClick={() => navigate("/badges")} data-testid="menu-badges">
                    <Award className="w-4 h-4 mr-2" />
                    Mis Logros
                  </DropdownMenuItem>
                )}
                {isAdmin && (
                  <>
                    <DropdownMenuSeparator />
                    <DropdownMenuItem onClick={() => navigate("/admin/usuarios")} data-testid="menu-admin-users">
                      <Users className="w-4 h-4 mr-2" />
                      Alumnos
                    </DropdownMenuItem>
                    <DropdownMenuItem onClick={() => navigate("/admin/checkins")} data-testid="menu-admin-checkins">
                      <CheckSquare className="w-4 h-4 mr-2" />
                      Check-ins
                    </DropdownMenuItem>
                    <DropdownMenuItem onClick={() => navigate("/admin/validar-badges")} data-testid="menu-validate-badges">
                      <Award className="w-4 h-4 mr-2" />
                      Validar Badges
                    </DropdownMenuItem>
                    {["admin", "gerencia"].includes(user?.role) && (
                      <>
                        <DropdownMenuItem onClick={() => navigate("/admin/niveles")} data-testid="menu-admin-levels">
                          <Layers className="w-4 h-4 mr-2" />
                          Niveles
                        </DropdownMenuItem>
                        <DropdownMenuItem onClick={() => navigate("/admin/badges")} data-testid="menu-admin-badges">
                          <Award className="w-4 h-4 mr-2" />
                          Badges
                        </DropdownMenuItem>
                        <DropdownMenuItem onClick={() => navigate("/admin/config")} data-testid="menu-admin-config">
                          <Settings className="w-4 h-4 mr-2" />
                          Configuración
                        </DropdownMenuItem>
                      </>
                    )}
                  </>
                )}
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={handleLogout} className="text-destructive" data-testid="menu-logout">
                  <LogOut className="w-4 h-4 mr-2" />
                  Cerrar Sesión
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </div>
    </nav>
  );
}
