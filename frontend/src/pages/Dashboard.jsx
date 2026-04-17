import { useState, useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import LoyaltyCard from "../components/LoyaltyCard";
import BadgeCard from "../components/BadgeCard";
import CheckinSuccessOverlay from "../components/CheckinSuccessOverlay";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Skeleton } from "../components/ui/skeleton";
import { Progress } from "../components/ui/progress";
import { toast } from "sonner";
import { 
  CalendarDays, TrendingUp, Award, ArrowRight, Clock, Users, 
  UserCheck, AlertTriangle, BarChart3, Trophy
} from "lucide-react";
import * as Icons from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Admin Dashboard Component
const AdminDashboard = ({ user }) => {
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/stats/dashboard`, {
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (response.ok) {
        const data = await response.json();
        setStats(data);
      }
    } catch (error) {
      console.error("Error fetching stats:", error);
    } finally {
      setIsLoading(false);
    }
  };

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-32 rounded-xl" />
        <div className="grid grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => <Skeleton key={i} className="h-24 rounded-xl" />)}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8" data-testid="admin-dashboard">
      {/* Welcome */}
      <div>
        <h1 className="text-3xl md:text-4xl font-bold">
          Panel de Administración
        </h1>
        <p className="text-muted-foreground mt-2">
          Bienvenido, {user?.nombre}. Aquí tienes el resumen del estudio.
        </p>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Card 
          className="hover-lift cursor-pointer transition-all hover:shadow-md"
          onClick={() => navigate("/admin/usuarios")}
          data-testid="stat-alumnos"
        >
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-full bg-black/5 flex items-center justify-center">
                <Users className="w-5 h-5" />
              </div>
              <div>
                <p className="text-xs text-muted-foreground uppercase tracking-wider">Alumnos</p>
                <p className="text-2xl font-bold">{stats?.usuarios?.total_alumnos || 0}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card 
          className="hover-lift cursor-pointer transition-all hover:shadow-md"
          onClick={() => navigate("/admin/checkins")}
          data-testid="stat-checkins"
        >
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-full bg-black/5 flex items-center justify-center">
                <CalendarDays className="w-5 h-5" />
              </div>
              <div>
                <p className="text-xs text-muted-foreground uppercase tracking-wider">Check-ins Hoy</p>
                <p className="text-2xl font-bold">{stats?.checkins?.hoy || 0}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card 
          className="hover-lift cursor-pointer transition-all hover:shadow-md"
          onClick={() => navigate("/admin/validar-badges")}
          data-testid="stat-badges"
        >
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-full bg-black/5 flex items-center justify-center">
                <Award className="w-5 h-5" />
              </div>
              <div>
                <p className="text-xs text-muted-foreground uppercase tracking-wider">Badges Otorgados</p>
                <p className="text-2xl font-bold">{stats?.badges?.total_otorgados || 0}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="hover-lift">
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-full bg-orange-100 flex items-center justify-center">
                <AlertTriangle className="w-5 h-5 text-orange-600" />
              </div>
              <div>
                <p className="text-xs text-muted-foreground uppercase tracking-wider">Inactivos</p>
                <p className="text-2xl font-bold">{stats?.usuarios_inactivos?.count || 0}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Main content grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Users by Level */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-lg flex items-center gap-2">
              <BarChart3 className="w-5 h-5" />
              Tarjetas por Nivel
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {stats?.usuarios_por_nivel?.map((level) => (
                <div key={level.level_id} className="space-y-2">
                  <div className="flex justify-between items-center">
                    <div className="flex items-center gap-2">
                      <div
                        className="w-8 h-8 rounded-lg"
                        style={{ background: level.color_bg }}
                      />
                      <span className="font-medium">{level.nombre}</span>
                    </div>
                    <span className="text-lg font-bold">{level.count}</span>
                  </div>
                  <Progress 
                    value={stats?.usuarios?.total_alumnos > 0 
                      ? (level.count / stats.usuarios.total_alumnos) * 100 
                      : 0} 
                    className="h-2"
                  />
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Badge Completion */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-lg flex items-center gap-2">
              <Trophy className="w-5 h-5" />
              Cumplimiento de Retos
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {stats?.badges?.por_badge?.slice(0, 5).map((badge) => (
                <div key={badge.badge_id} className="space-y-2">
                  <div className="flex justify-between items-center">
                    <span className="font-medium">{badge.nombre}</span>
                    <span className="text-sm text-muted-foreground">
                      {badge.earned_count} ({badge.completion_rate}%)
                    </span>
                  </div>
                  <Progress value={badge.completion_rate} className="h-2" />
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Check-ins Summary */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-lg flex items-center gap-2">
              <UserCheck className="w-5 h-5" />
              Resumen de Check-ins
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-3 gap-4 text-center">
              <div className="p-4 bg-muted rounded-lg">
                <p className="text-2xl font-bold">{stats?.checkins?.hoy || 0}</p>
                <p className="text-xs text-muted-foreground">Hoy</p>
              </div>
              <div className="p-4 bg-muted rounded-lg">
                <p className="text-2xl font-bold">{stats?.checkins?.semana || 0}</p>
                <p className="text-xs text-muted-foreground">Esta semana</p>
              </div>
              <div className="p-4 bg-muted rounded-lg">
                <p className="text-2xl font-bold">{stats?.checkins?.mes || 0}</p>
                <p className="text-xs text-muted-foreground">Este mes</p>
              </div>
            </div>
            <div className="mt-4 text-center">
              <p className="text-sm text-muted-foreground">
                Total histórico: <span className="font-bold">{stats?.checkins?.total || 0}</span> check-ins
              </p>
            </div>
          </CardContent>
        </Card>

        {/* Inactive Users Alert */}
        <Card className={stats?.usuarios_inactivos?.count > 0 ? "border-orange-200" : ""}>
          <CardHeader className="pb-3">
            <CardTitle className="text-lg flex items-center gap-2">
              <AlertTriangle className={`w-5 h-5 ${stats?.usuarios_inactivos?.count > 0 ? "text-orange-500" : ""}`} />
              Alumnos Inactivos
              <span className="text-xs text-muted-foreground ml-auto">
                +{stats?.usuarios_inactivos?.threshold_days || 30} días sin visita
              </span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            {stats?.usuarios_inactivos?.count === 0 ? (
              <p className="text-center text-muted-foreground py-4">
                ¡Excelente! Todos los alumnos están activos.
              </p>
            ) : (
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {stats?.usuarios_inactivos?.usuarios?.slice(0, 5).map((user) => (
                  <div key={user.user_id} className="flex justify-between items-center p-2 bg-muted/50 rounded">
                    <div>
                      <p className="font-medium text-sm">{user.nombre} {user.apellido}</p>
                      <p className="text-xs text-muted-foreground">{user.numero_socio}</p>
                    </div>
                    <p className="text-xs text-muted-foreground">
                      {user.last_checkin 
                        ? new Date(user.last_checkin).toLocaleDateString("es-MX")
                        : "Sin visitas"}
                    </p>
                  </div>
                ))}
                {stats?.usuarios_inactivos?.count > 5 && (
                  <p className="text-xs text-muted-foreground text-center pt-2">
                    y {stats.usuarios_inactivos.count - 5} más...
                  </p>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions */}
      <div className="flex flex-wrap gap-4">
        <Button onClick={() => navigate("/admin/checkins")} className="rounded-full">
          <UserCheck className="w-4 h-4 mr-2" />
          Registrar Check-in
        </Button>
        <Button onClick={() => navigate("/admin/usuarios")} variant="outline" className="rounded-full">
          <Users className="w-4 h-4 mr-2" />
          Ver Alumnos
        </Button>
        {user?.role === "superadmin" && (
          <>
            <Button onClick={() => navigate("/admin/badges")} variant="outline" className="rounded-full">
              <Award className="w-4 h-4 mr-2" />
              Gestionar Badges
            </Button>
          </>
        )}
      </div>
    </div>
  );
};

// Alumno Dashboard Component
const AlumnoDashboard = ({ user, levels, badges, userBadges, checkins, config }) => {
  const navigate = useNavigate();
  const [walletLoading, setWalletLoading] = useState(false);

  const handleDownloadWallet = async () => {
    setWalletLoading(true);
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/wallet/google/link`, {
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (response.ok) {
        const data = await response.json();
        if (data.wallet_link) {
          window.open(data.wallet_link, "_blank");
        }
      } else {
        toast.error("No se pudo generar el enlace de Google Wallet");
      }
    } catch (error) {
      console.error("Error getting wallet link:", error);
      toast.error("Error al obtener enlace de Wallet");
    } finally {
      setWalletLoading(false);
    }
  };

  const getCurrentLevel = () => {
    if (!levels.length || !user) return null;
    return levels.find((l) => l.orden === user.nivel_actual) || levels[0];
  };

  const getNextLevel = () => {
    if (!levels.length || !user) return null;
    return levels.find((l) => l.orden === user.nivel_actual + 1);
  };

  const getProgressToNextLevel = () => {
    const nextLevel = getNextLevel();
    const currentLevel = getCurrentLevel();
    if (!nextLevel || !currentLevel || !user) return 100;
    
    // Use checkins_periodo (current cycle visits) instead of total_checkins
    const checkinsPeriodo = user.cycle_info?.checkins_periodo ?? user.checkins_periodo ?? 0;
    const currentMin = currentLevel.min_checkins;
    const nextMin = nextLevel.min_checkins;
    const progress = ((checkinsPeriodo - currentMin) / (nextMin - currentMin)) * 100;
    return Math.min(Math.max(progress, 0), 100);
  };

  const getBadgeProgress = (badge) => {
    if (!user) return 0;
    const earned = userBadges.some((ub) => ub.badge_id === badge.badge_id);
    if (earned) return 100;
    
    if (badge.requisito_tipo === "checkins") {
      return Math.min((user.total_checkins / badge.requisito_valor) * 100, 100);
    }
    if (badge.requisito_tipo === "nivel") {
      return user.nivel_actual >= badge.requisito_valor ? 100 : (user.nivel_actual / badge.requisito_valor) * 100;
    }
    // For manual types, we don't show progress in dashboard summary
    return 0;
  };

  const currentLevel = getCurrentLevel();
  const nextLevel = getNextLevel();

  return (
    <>
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl md:text-4xl font-bold">
          ¡Hola, {user?.nombre}!
        </h1>
      </div>

      {/* Main content grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Left column - Loyalty Card */}
        <div className="lg:col-span-5">
          <LoyaltyCard
            user={user}
            levelInfo={currentLevel}
            cardDescription={config?.card_description}
            cycleInfo={user?.cycle_info}
            onDownloadWallet={handleDownloadWallet}
            walletLoading={walletLoading}
          />
        </div>

        {/* Right column - Progress and checkins */}
        <div className="lg:col-span-7 space-y-6">
          {/* Progress to next level - same design as Mi TBN Rewards */}
          {nextLevel && (
            <Card className="cursor-pointer hover:shadow-md transition-shadow" onClick={() => navigate("/mi-membresia")}>
              <CardContent className="p-4">
                <div className="flex items-center gap-2 mb-2">
                  <TrendingUp className="w-4 h-4" />
                  <h3 className="font-semibold text-sm">
                    {nextLevel.min_checkins - (user?.cycle_info?.checkins_periodo ?? user?.checkins_periodo ?? 0)} visitas más para ser {nextLevel.nombre}
                  </h3>
                </div>
                <div className="flex items-center justify-between mb-1.5">
                  <div className="flex items-center gap-2">
                    <div
                      className="w-7 h-7 rounded-lg"
                      style={{ background: currentLevel?.color_bg }}
                    />
                    <span className="text-sm font-medium">{currentLevel?.nombre}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-medium">{nextLevel.nombre}</span>
                    <div
                      className="w-7 h-7 rounded-lg"
                      style={{ background: nextLevel.color_bg }}
                    />
                  </div>
                </div>
                <Progress value={getProgressToNextLevel()} className="h-2.5 mb-1" />
                <div className="flex justify-between text-xs text-muted-foreground">
                  <span>{user?.cycle_info?.checkins_periodo ?? user?.checkins_periodo ?? 0} visitas</span>
                  <span>{nextLevel.min_checkins} visitas</span>
                </div>
                <p className="text-xs text-muted-foreground text-center mt-1.5">
                  Período: {user?.cycle_info?.periodo_inicio
                    ? new Date(user.cycle_info.periodo_inicio).toLocaleDateString("es-MX", { day: "numeric", month: "short" })
                    : user?.periodo_inicio
                    ? new Date(user.periodo_inicio).toLocaleDateString("es-MX", { day: "numeric", month: "short" })
                    : "--"} - {user?.cycle_info?.periodo_inicio && config?.retention_period_days
                    ? new Date(new Date(user.cycle_info.periodo_inicio).getTime() + config.retention_period_days * 86400000).toLocaleDateString("es-MX", { day: "numeric", month: "short" })
                    : user?.periodo_inicio && config?.retention_period_days
                    ? new Date(new Date(user.periodo_inicio).getTime() + config.retention_period_days * 86400000).toLocaleDateString("es-MX", { day: "numeric", month: "short" })
                    : "--"}
                </p>
              </CardContent>
            </Card>
          )}

          {/* Recent checkins - max 3, clickable */}
          <Card className="cursor-pointer hover:shadow-md transition-shadow" onClick={() => navigate("/mis-visitas")} data-testid="recent-checkins-card">
            <CardHeader className="pb-3">
              <div className="flex justify-between items-center">
                <CardTitle className="text-lg">Visitas Recientes</CardTitle>
                <div className="flex items-center gap-1 text-xs text-muted-foreground">
                  Ver historial <ArrowRight className="w-3 h-3" />
                </div>
              </div>
            </CardHeader>
            <CardContent>
              {checkins.length === 0 ? (
                <p className="text-muted-foreground text-center py-4">
                  Aún no tienes visitas registradas
                </p>
              ) : (
                <div className="space-y-3">
                  {checkins.slice(0, 3).map((checkin) => (
                    <div
                      key={checkin.checkin_id}
                      className="flex items-center justify-between py-2 border-b last:border-0"
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-full bg-black/5 flex items-center justify-center">
                          <CalendarDays className="w-4 h-4" />
                        </div>
                        <div>
                          <p className="text-sm font-medium">Check-in</p>
                          <p className="text-xs text-muted-foreground">
                            {new Date(checkin.created_at).toLocaleDateString("es-MX", {
                              weekday: "long",
                              day: "numeric",
                              month: "short",
                            })}
                          </p>
                        </div>
                      </div>
                      {checkin.validated && (
                        <span className="text-xs bg-green-100 text-green-800 px-2 py-1 rounded-full">
                          Validado
                        </span>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Logros card - moved below checkins */}
          <Card className="hover-lift cursor-pointer" onClick={() => navigate("/badges")} data-testid="logros-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-black/5 flex items-center justify-center shrink-0">
                  <Award className="w-5 h-5" />
                </div>
                <div className="flex-1">
                  <p className="text-xs text-muted-foreground uppercase tracking-wider">Logros</p>
                  <p className="text-2xl font-bold">{userBadges.length}<span className="text-sm font-normal text-muted-foreground">/{badges.filter(b => b.activo).length}</span></p>
                </div>
                <div className="flex items-center gap-1 text-xs text-muted-foreground">
                  Ver todos <ArrowRight className="w-3 h-3" />
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Badges section - Last 8 completed badges as table */}
      {userBadges.length > 0 && (
        <div className="mt-12">
          <div className="flex justify-between items-center mb-6">
            <div>
              <h2 className="text-2xl font-bold">Últimos Logros</h2>
              <p className="text-muted-foreground">Tus badges más recientes</p>
            </div>
            <Button
              variant="outline"
              className="rounded-full"
              onClick={() => navigate("/badges")}
              data-testid="view-all-badges-btn"
            >
              Ver todos
              <ArrowRight className="w-4 h-4 ml-2" />
            </Button>
          </div>

          <Card>
            <CardContent className="p-0">
              <table className="w-full">
                <tbody>
                  {userBadges
                    .sort((a, b) => new Date(b.earned_at) - new Date(a.earned_at))
                    .slice(0, 8)
                    .map((userBadge) => {
                      const badge = badges.find((b) => b.badge_id === userBadge.badge_id);
                      if (!badge) return null;
                      const BadgeIcon = Icons[badge.icono] || Icons.Award;
                      const isCustomIcon = badge.icono_tipo === "custom";
                      const difColors = { "1": "#22c55e", "2": "#eab308", "3": "#f97316", "4": "#ef4444" };
                      const iconColor = difColors[String(badge.dificultad)] || difColors["1"];
                      return (
                        <tr
                          key={userBadge.user_badge_id || badge.badge_id}
                          className="border-b last:border-0 hover:bg-muted/30 cursor-pointer transition-colors"
                          onClick={() => navigate("/badges")}
                          data-testid={`logro-row-${badge.badge_id}`}
                        >
                          <td className="px-4 py-3 w-14">
                            <div
                              className="w-10 h-10 rounded-full flex items-center justify-center shrink-0"
                              style={{ background: iconColor, color: "#fff" }}
                            >
                              {isCustomIcon ? (
                                <img src={badge.icono} alt={badge.nombre} className="w-5 h-5 object-contain" />
                              ) : (
                                <BadgeIcon className="w-5 h-5" />
                              )}
                            </div>
                          </td>
                          <td className="py-3 pr-4">
                            <div className="flex items-center gap-2 flex-wrap">
                              <p className="font-medium text-sm">{badge.nombre}</p>
                              <span
                                className="px-2 py-0.5 rounded-full text-[10px] font-medium"
                                style={{
                                  background: { "1": "#dcfce7", "2": "#fef9c3", "3": "#ffedd5", "4": "#fee2e2" }[String(badge.dificultad)] || "#dcfce7",
                                  color: { "1": "#166534", "2": "#854d0e", "3": "#9a3412", "4": "#991b1b" }[String(badge.dificultad)] || "#166534",
                                }}
                              >
                                {{ "1": "Facil", "2": "Medio", "3": "Dificil", "4": "Extremo" }[String(badge.dificultad)] || "Facil"}
                              </span>
                            </div>
                          </td>
                          <td className="py-3 pr-4 text-right">
                            <span className="text-xs text-muted-foreground whitespace-nowrap">
                              {new Date(userBadge.earned_at).toLocaleDateString("es-MX", {
                                day: "numeric",
                                month: "short",
                                year: "numeric",
                              })}
                            </span>
                          </td>
                        </tr>
                      );
                    })}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </div>
      )}

      {/* No badges yet message */}
      {userBadges.length === 0 && (
        <div className="mt-12">
          <div className="flex justify-between items-center mb-6">
            <div>
              <h2 className="text-2xl font-bold">Tus Logros</h2>
              <p className="text-muted-foreground">Desbloquea badges completando retos</p>
            </div>
            <Button
              variant="outline"
              className="rounded-full"
              onClick={() => navigate("/badges")}
              data-testid="view-all-badges-btn"
            >
              Ver retos
              <ArrowRight className="w-4 h-4 ml-2" />
            </Button>
          </div>
          <Card className="bg-muted/30">
            <CardContent className="p-8 text-center">
              <Award className="w-12 h-12 mx-auto mb-4 text-muted-foreground" />
              <p className="text-muted-foreground">
                Aún no tienes badges. ¡Completa retos para desbloquearlos!
              </p>
            </CardContent>
          </Card>
        </div>
      )}
    </>
  );
};

// Main Dashboard Component
export default function Dashboard() {
  const [user, setUser] = useState(null);
  const [levels, setLevels] = useState([]);
  const [badges, setBadges] = useState([]);
  const [userBadges, setUserBadges] = useState([]);
  const [checkins, setCheckins] = useState([]);
  const [config, setConfig] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  
  // State for real-time check-in notification (alumno)
  const [showCheckinOverlay, setShowCheckinOverlay] = useState(false);
  const [checkinNotificationData, setCheckinNotificationData] = useState(null);
  const pollingIntervalRef = useRef(null);

  useEffect(() => {
    fetchData();
    
    return () => {
      // Cleanup polling on unmount
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
      }
    };
  }, []);

  // Start polling for check-in notifications when user is alumno
  useEffect(() => {
    if (user && user.role === "alumno") {
      // Poll every 3 seconds for new check-in notifications
      pollingIntervalRef.current = setInterval(async () => {
        const token = localStorage.getItem("session_token");
        const headers = token ? { Authorization: `Bearer ${token}` } : {};
        
        try {
          const response = await fetch(`${API}/notifications/last-checkin`, {
            credentials: "include",
            headers,
          });
          
          if (response.ok) {
            const data = await response.json();
            if (data.has_notification) {
              // Show the success overlay
              setCheckinNotificationData({
                userName: `${data.user_data.nombre} ${data.user_data.apellido}`,
                userLevel: data.user_data.nivel_nombre,
                totalCheckins: data.user_data.total_checkins,
              });
              setShowCheckinOverlay(true);
              
              // Refresh data to update UI
              fetchData();
            }
          }
        } catch (error) {
          console.error("Error polling for check-in notifications:", error);
        }
      }, 3000);
    }
    
    return () => {
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
      }
    };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  const fetchData = async () => {
    const token = localStorage.getItem("session_token");
    const headers = token ? { Authorization: `Bearer ${token}` } : {};

    try {
      const userResponse = await fetch(`${API}/auth/me`, {
        credentials: "include",
        headers,
      });
      if (userResponse.ok) {
        const userData = await userResponse.json();
        setUser(userData);
        localStorage.setItem("user", JSON.stringify(userData));

        // Only fetch alumno-specific data if user is alumno
        if (userData.role === "alumno") {
          const [levelsRes, badgesRes, userBadgesRes, checkinsRes, configRes] = await Promise.all([
            fetch(`${API}/levels/`, { credentials: "include", headers }),
            fetch(`${API}/badges/`, { credentials: "include", headers }),
            fetch(`${API}/badges/user/${userData.user_id}`, { credentials: "include", headers }),
            fetch(`${API}/checkins/`, { credentials: "include", headers }),
            fetch(`${API}/config/`, { credentials: "include", headers }),
          ]);

          if (levelsRes.ok) setLevels(await levelsRes.json());
          if (badgesRes.ok) setBadges(await badgesRes.json());
          if (userBadgesRes.ok) setUserBadges(await userBadgesRes.json());
          if (checkinsRes.ok) setCheckins(await checkinsRes.json());
          if (configRes.ok) setConfig(await configRes.json());
        }
      }
    } catch (error) {
      console.error("Error fetching data:", error);
      toast.error("Error al cargar datos");
    } finally {
      setIsLoading(false);
    }
  };

  const handleCloseCheckinOverlay = () => {
    setShowCheckinOverlay(false);
    setCheckinNotificationData(null);
  };

  const isAdmin = user?.role && ["superadmin", "staff"].includes(user.role);

  if (isLoading) {
    return (
      <div className="min-h-screen bg-white">
        <Navbar />
        <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
            <div className="lg:col-span-5">
              <Skeleton className="aspect-[1.586/1] rounded-2xl" />
            </div>
            <div className="lg:col-span-7 space-y-6">
              <Skeleton className="h-32 rounded-xl" />
              <Skeleton className="h-48 rounded-xl" />
            </div>
          </div>
        </main>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-white" data-testid="dashboard-page">
      <Navbar />
      
      {/* Check-in Success Overlay for Alumno */}
      <CheckinSuccessOverlay
        isVisible={showCheckinOverlay}
        userName={checkinNotificationData?.userName}
        userLevel={checkinNotificationData?.userLevel}
        totalCheckins={checkinNotificationData?.totalCheckins}
        onClose={handleCloseCheckinOverlay}
      />
      
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 md:py-12">
        {isAdmin ? (
          <AdminDashboard user={user} />
        ) : (
          <AlumnoDashboard
            user={user}
            levels={levels}
            badges={badges}
            userBadges={userBadges}
            checkins={checkins}
            config={config}
          />
        )}
      </main>
    </div>
  );
}
