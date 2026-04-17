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
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "./ui/sheet";
import { Avatar, AvatarFallback, AvatarImage } from "./ui/avatar";
import { 
  Bell, 
  User, 
  LogOut, 
  Settings, 
  Award,
  Users,
  CheckSquare,
  LayoutDashboard,
  QrCode,
  Menu,
  BarChart3,
  CalendarDays,
  Crown,
  FileText
} from "lucide-react";
import { toast } from "sonner";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function Navbar() {
  const navigate = useNavigate();
  const location = useLocation();
  const [user, setUser] = useState(null);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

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

  const isAdmin = user?.role && ["superadmin", "staff"].includes(user.role);
  const isSuperadmin = user?.role === "superadmin";

  const getInitials = (nombre, apellido) => {
    return `${nombre?.[0] || ""}${apellido?.[0] || ""}`.toUpperCase() || "U";
  };

  const handleMobileNavClick = (path) => {
    navigate(path);
    setMobileMenuOpen(false);
  };

  // Navigation items for admin
  const adminNavItems = [
    { path: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { path: "/admin/checkins", label: "Check-ins", icon: CheckSquare },
    { path: "/admin/usuarios", label: "Alumnos", icon: Users },
    { path: "/admin/validar-badges", label: "Validar Badges", icon: Award },
  ];

  const adminSuperadminItems = [
    { path: "/admin/analytics", label: "Analytics", icon: BarChart3 },
    { path: "/admin/config", label: "Configuración", icon: Settings },
  ];

  // Navigation items for alumno
  const alumnoNavItems = [
    { path: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { path: "/badges", label: "Mis Logros", icon: Award },
    { path: "/mis-visitas", label: "Mis Visitas", icon: CalendarDays },
    { path: "/mi-membresia", label: "Mi TBN Rewards", icon: Crown },
    { path: "/terminos", label: "Términos", icon: FileText },
  ];

  const navItems = isAdmin ? adminNavItems : alumnoNavItems;

  return (
    <nav className="sticky top-0 z-50 w-full bg-white border-b border-border">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          {/* Left side - Hamburger menu (mobile) + Logo */}
          <div className="flex items-center gap-2">
            {/* Mobile menu hamburger */}
            <Sheet open={mobileMenuOpen} onOpenChange={setMobileMenuOpen}>
              <SheetTrigger asChild>
                <Button variant="ghost" size="icon" className="md:hidden rounded-full" data-testid="mobile-menu-btn">
                  <Menu className="w-5 h-5" />
                </Button>
              </SheetTrigger>
              <SheetContent side="left" className="w-72">
                <SheetHeader>
                  <SheetTitle>
                    <img 
                      src="https://customer-assets.emergentagent.com/job_balance-nation/artifacts/lbh3iuuj_TBN%20Logo_Negro.png" 
                      alt="The Balance Nation"
                      className="h-8 w-auto"
                    />
                  </SheetTitle>
                </SheetHeader>
                <div className="mt-6 flex flex-col gap-1">
                  {navItems.map((item) => {
                    const Icon = item.icon;
                    const isActive = location.pathname === item.path;
                    return (
                      <Button
                        key={item.path}
                        variant={isActive ? "secondary" : "ghost"}
                        className="w-full justify-start rounded-lg"
                        onClick={() => handleMobileNavClick(item.path)}
                      >
                        <Icon className="w-4 h-4 mr-3" />
                        {item.label}
                      </Button>
                    );
                  })}
                  
                  {isAdmin && isSuperadmin && (
                    <>
                      <div className="my-2 border-t" />
                      {adminSuperadminItems.map((item) => {
                        const Icon = item.icon;
                        const isActive = location.pathname.startsWith(item.path);
                        return (
                          <Button
                            key={item.path}
                            variant={isActive ? "secondary" : "ghost"}
                            className="w-full justify-start rounded-lg"
                            onClick={() => handleMobileNavClick(item.path)}
                          >
                            <Icon className="w-4 h-4 mr-3" />
                            {item.label}
                          </Button>
                        );
                      })}
                    </>
                  )}
                </div>
              </SheetContent>
            </Sheet>

            {/* Logo */}
            <Link to="/dashboard" className="flex items-center gap-2" data-testid="nav-logo">
              <img 
                src="https://customer-assets.emergentagent.com/job_balance-nation/artifacts/lbh3iuuj_TBN%20Logo_Negro.png" 
                alt="The Balance Nation"
                className="h-8 w-auto"
              />
            </Link>
          </div>

          {/* Desktop Navigation links */}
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
            {!isAdmin && (
              <Link to="/mis-visitas">
                <Button
                  variant={location.pathname === "/mis-visitas" ? "secondary" : "ghost"}
                  size="sm"
                  className="rounded-full"
                  data-testid="nav-mis-visitas"
                >
                  <CalendarDays className="w-4 h-4 mr-2" />
                  Mis Visitas
                </Button>
              </Link>
            )}
            {!isAdmin && (
              <Link to="/mi-membresia">
                <Button
                  variant={location.pathname === "/mi-membresia" ? "secondary" : "ghost"}
                  size="sm"
                  className="rounded-full"
                  data-testid="nav-mi-membresia"
                >
                  <Crown className="w-4 h-4 mr-2" />
                  Mi TBN Rewards
                </Button>
              </Link>
            )}
            {!isAdmin && (
              <Link to="/terminos">
                <Button
                  variant={location.pathname === "/terminos" ? "secondary" : "ghost"}
                  size="sm"
                  className="rounded-full"
                  data-testid="nav-terminos"
                >
                  <FileText className="w-4 h-4 mr-2" />
                  Términos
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
                {isSuperadmin && (
                  <Link to="/admin/analytics">
                    <Button
                      variant={location.pathname === "/admin/analytics" ? "secondary" : "ghost"}
                      size="sm"
                      className="rounded-full"
                      data-testid="nav-analytics"
                    >
                      <BarChart3 className="w-4 h-4 mr-2" />
                      Analytics
                    </Button>
                  </Link>
                )}
                {isSuperadmin && (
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

            {/* User menu - Simplified: only Profile, Config (for admin), Logout */}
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
                    {user?.role === "superadmin" ? "Super Admin" : 
                     user?.role === "staff" ? "Staff" : "Alumno"}
                  </p>
                </div>
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={() => navigate("/perfil")} data-testid="menu-profile">
                  <User className="w-4 h-4 mr-2" />
                  Mi Perfil
                </DropdownMenuItem>
                {isAdmin && isSuperadmin && (
                  <DropdownMenuItem onClick={() => navigate("/admin/config")} data-testid="menu-admin-config">
                    <Settings className="w-4 h-4 mr-2" />
                    Configuración
                  </DropdownMenuItem>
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

      {/* Floating QR button for mobile - admin/staff only */}
      {isAdmin && (
        <div className="md:hidden fixed bottom-6 left-1/2 -translate-x-1/2 z-50">
          <Button
            onClick={() => navigate("/admin/qr-checkin")}
            className="rounded-full w-14 h-14 shadow-lg bg-black hover:bg-black/90 p-0"
            data-testid="floating-qr-btn"
          >
            <QrCode className="w-6 h-6 text-white" />
          </Button>
        </div>
      )}
    </nav>
  );
}
