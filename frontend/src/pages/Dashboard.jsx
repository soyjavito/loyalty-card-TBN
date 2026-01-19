import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import LoyaltyCard from "../components/LoyaltyCard";
import BadgeCard from "../components/BadgeCard";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Skeleton } from "../components/ui/skeleton";
import { toast } from "sonner";
import { CalendarDays, TrendingUp, Award, ArrowRight, Clock } from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function Dashboard() {
  const navigate = useNavigate();
  const [user, setUser] = useState(null);
  const [levels, setLevels] = useState([]);
  const [badges, setBadges] = useState([]);
  const [userBadges, setUserBadges] = useState([]);
  const [checkins, setCheckins] = useState([]);
  const [config, setConfig] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    const token = localStorage.getItem("session_token");
    const headers = token ? { Authorization: `Bearer ${token}` } : {};

    try {
      // Fetch user data
      const userResponse = await fetch(`${API}/auth/me`, {
        credentials: "include",
        headers,
      });
      if (userResponse.ok) {
        const userData = await userResponse.json();
        setUser(userData);
        localStorage.setItem("user", JSON.stringify(userData));
      }

      // Fetch levels
      const levelsResponse = await fetch(`${API}/levels`, {
        credentials: "include",
        headers,
      });
      if (levelsResponse.ok) {
        const levelsData = await levelsResponse.json();
        setLevels(levelsData);
      }

      // Fetch all badges
      const badgesResponse = await fetch(`${API}/badges`, {
        credentials: "include",
        headers,
      });
      if (badgesResponse.ok) {
        const badgesData = await badgesResponse.json();
        setBadges(badgesData);
      }

      // Fetch user badges
      const storedUser = JSON.parse(localStorage.getItem("user") || "{}");
      if (storedUser.user_id) {
        const userBadgesResponse = await fetch(`${API}/badges/user/${storedUser.user_id}`, {
          credentials: "include",
          headers,
        });
        if (userBadgesResponse.ok) {
          const userBadgesData = await userBadgesResponse.json();
          setUserBadges(userBadgesData);
        }
      }

      // Fetch checkins
      const checkinsResponse = await fetch(`${API}/checkins`, {
        credentials: "include",
        headers,
      });
      if (checkinsResponse.ok) {
        const checkinsData = await checkinsResponse.json();
        setCheckins(checkinsData);
      }

      // Fetch config
      const configResponse = await fetch(`${API}/config`, {
        credentials: "include",
        headers,
      });
      if (configResponse.ok) {
        const configData = await configResponse.json();
        setConfig(configData);
      }
    } catch (error) {
      console.error("Error fetching data:", error);
      toast.error("Error al cargar datos");
    } finally {
      setIsLoading(false);
    }
  };

  const handleDownloadWallet = async () => {
    toast.info("Función de wallet próximamente disponible");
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
    
    const currentMin = currentLevel.min_checkins;
    const nextMin = nextLevel.min_checkins;
    const progress = ((user.total_checkins - currentMin) / (nextMin - currentMin)) * 100;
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
    return 0;
  };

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

  const currentLevel = getCurrentLevel();
  const nextLevel = getNextLevel();

  return (
    <div className="min-h-screen bg-white" data-testid="dashboard-page">
      <Navbar />
      
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 md:py-12">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl md:text-4xl font-bold font-['Syne']">
            ¡Hola, {user?.nombre}!
          </h1>
          <p className="text-muted-foreground mt-2">
            Tu progreso en el camino del bienestar
          </p>
        </div>

        {/* Main content grid */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          {/* Left column - Loyalty Card */}
          <div className="lg:col-span-5">
            <LoyaltyCard
              user={user}
              levelInfo={currentLevel}
              cardDescription={config?.card_description}
              onDownloadWallet={handleDownloadWallet}
            />
          </div>

          {/* Right column - Stats and progress */}
          <div className="lg:col-span-7 space-y-6">
            {/* Stats cards */}
            <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
              <Card className="hover-lift">
                <CardContent className="p-4">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-full bg-black/5 flex items-center justify-center">
                      <CalendarDays className="w-5 h-5" />
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground uppercase tracking-wider">Visitas</p>
                      <p className="text-2xl font-bold font-['Syne']">{user?.total_checkins || 0}</p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card className="hover-lift">
                <CardContent className="p-4">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-full bg-black/5 flex items-center justify-center">
                      <TrendingUp className="w-5 h-5" />
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground uppercase tracking-wider">Nivel</p>
                      <p className="text-2xl font-bold font-['Syne']">{currentLevel?.nombre || "Bronce"}</p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card className="hover-lift col-span-2 md:col-span-1">
                <CardContent className="p-4">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-full bg-black/5 flex items-center justify-center">
                      <Award className="w-5 h-5" />
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground uppercase tracking-wider">Logros</p>
                      <p className="text-2xl font-bold font-['Syne']">{userBadges.length}</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Progress to next level */}
            {nextLevel && (
              <Card>
                <CardContent className="p-6">
                  <div className="flex justify-between items-center mb-4">
                    <div>
                      <h3 className="font-semibold">Progreso al siguiente nivel</h3>
                      <p className="text-sm text-muted-foreground">
                        {nextLevel.min_checkins - user?.total_checkins} visitas más para {nextLevel.nombre}
                      </p>
                    </div>
                    <div
                      className="w-12 h-12 rounded-xl flex items-center justify-center text-xs font-bold"
                      style={{
                        background: nextLevel.color_bg,
                        color: nextLevel.color_text,
                        border: `2px solid ${nextLevel.color_border}`,
                      }}
                    >
                      {nextLevel.nombre.slice(0, 2).toUpperCase()}
                    </div>
                  </div>
                  <div className="w-full h-3 bg-muted rounded-full overflow-hidden">
                    <div
                      className="h-full bg-black rounded-full transition-all duration-500"
                      style={{ width: `${getProgressToNextLevel()}%` }}
                    />
                  </div>
                  <div className="flex justify-between mt-2 text-xs text-muted-foreground">
                    <span>{user?.total_checkins} visitas</span>
                    <span>{nextLevel.min_checkins} visitas</span>
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Recent checkins */}
            <Card>
              <CardHeader className="pb-3">
                <div className="flex justify-between items-center">
                  <CardTitle className="text-lg">Visitas Recientes</CardTitle>
                  <Clock className="w-4 h-4 text-muted-foreground" />
                </div>
              </CardHeader>
              <CardContent>
                {checkins.length === 0 ? (
                  <p className="text-muted-foreground text-center py-4">
                    Aún no tienes visitas registradas
                  </p>
                ) : (
                  <div className="space-y-3">
                    {checkins.slice(0, 5).map((checkin) => (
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
          </div>
        </div>

        {/* Badges section */}
        <div className="mt-12">
          <div className="flex justify-between items-center mb-6">
            <div>
              <h2 className="text-2xl font-bold font-['Syne']">Tus Logros</h2>
              <p className="text-muted-foreground">Desbloquea badges completando retos</p>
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

          <div className="grid grid-cols-3 sm:grid-cols-4 md:grid-cols-5 lg:grid-cols-6 gap-6">
            {badges.slice(0, 6).map((badge) => {
              const earned = userBadges.some((ub) => ub.badge_id === badge.badge_id);
              const userBadge = userBadges.find((ub) => ub.badge_id === badge.badge_id);
              return (
                <BadgeCard
                  key={badge.badge_id}
                  badge={earned ? { ...badge, ...userBadge } : badge}
                  earned={earned}
                  progress={getBadgeProgress(badge)}
                />
              );
            })}
          </div>
        </div>
      </main>
    </div>
  );
}
