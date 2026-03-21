import { useState, useEffect } from "react";
import Navbar from "../components/Navbar";
import { Card, CardContent } from "../components/ui/card";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "../components/ui/dialog";
import { Skeleton } from "../components/ui/skeleton";
import { Progress } from "../components/ui/progress";
import { toast } from "sonner";
import { Award, Lock, CheckCircle2 } from "lucide-react";
import * as Icons from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function BadgesPage() {
  const [user, setUser] = useState(null);
  const [badges, setBadges] = useState([]);
  const [userBadges, setUserBadges] = useState([]);
  const [badgeProgress, setBadgeProgress] = useState({});
  const [isLoading, setIsLoading] = useState(true);
  const [selectedBadge, setSelectedBadge] = useState(null);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    const token = localStorage.getItem("session_token");
    const headers = token ? { Authorization: `Bearer ${token}` } : {};

    try {
      // Fetch user
      const userResponse = await fetch(`${API}/auth/me`, {
        credentials: "include",
        headers,
      });
      if (userResponse.ok) {
        const userData = await userResponse.json();
        setUser(userData);

        // Fetch user badges
        const userBadgesResponse = await fetch(`${API}/badges/user/${userData.user_id}`, {
          credentials: "include",
          headers,
        });
        if (userBadgesResponse.ok) {
          const userBadgesData = await userBadgesResponse.json();
          setUserBadges(userBadgesData);
        }
        
        // Fetch badge progress for acciones_acumuladas type badges
        const progressResponse = await fetch(`${API}/badges/my-progress`, {
          credentials: "include",
          headers,
        });
        if (progressResponse.ok) {
          const progressData = await progressResponse.json();
          const progressMap = {};
          progressData.forEach(p => {
            progressMap[p.badge_id] = p.current_progress;
          });
          setBadgeProgress(progressMap);
        }
      }

      // Fetch all badges
      const badgesResponse = await fetch(`${API}/badges/`, {
        credentials: "include",
        headers,
      });
      if (badgesResponse.ok) {
        const badgesData = await badgesResponse.json();
        setBadges(badgesData.filter(b => b.activo));
      }
    } catch (error) {
      console.error("Error fetching data:", error);
      toast.error("Error al cargar datos");
    } finally {
      setIsLoading(false);
    }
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
    if (badge.requisito_tipo === "acciones_acumuladas") {
      const progress = badgeProgress[badge.badge_id] || 0;
      return Math.min((progress / badge.requisito_valor) * 100, 100);
    }
    return 0;
  };

  const getBadgeCurrentProgress = (badge) => {
    if (badge.requisito_tipo === "checkins") {
      return user?.total_checkins || 0;
    }
    if (badge.requisito_tipo === "acciones_acumuladas") {
      return badgeProgress[badge.badge_id] || 0;
    }
    return 0;
  };

  const getRequirementText = (badge) => {
    if (badge.requisito_tipo === "checkins") {
      return `Completar ${badge.requisito_valor} visitas`;
    }
    if (badge.requisito_tipo === "nivel") {
      return `Alcanzar nivel ${badge.requisito_valor}`;
    }
    if (badge.requisito_tipo === "dias_consecutivos") {
      return `Asistir ${badge.requisito_valor} días consecutivos`;
    }
    if (badge.requisito_tipo === "acciones_acumuladas") {
      return `Completar ${badge.requisito_valor} acciones`;
    }
    if (badge.requisito_tipo === "custom") {
      return "Logro especial - validado manualmente";
    }
    return `Requisito: ${badge.requisito_valor}`;
  };

  const isEarned = (badge) => userBadges.some((ub) => ub.badge_id === badge.badge_id);

  const earnedCount = badges.filter(b => isEarned(b)).length;
  const pendingCount = badges.filter(b => !isEarned(b)).length;

  if (isLoading) {
    return (
      <div className="min-h-screen bg-white">
        <Navbar />
        <main className="max-w-5xl mx-auto px-4 py-8">
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
            {[...Array(8)].map((_, i) => (
              <Skeleton key={i} className="aspect-square rounded-xl" />
            ))}
          </div>
        </main>
      </div>
    );
  }

  const IconComponent = selectedBadge ? (Icons[selectedBadge.icono] || Icons.Award) : Icons.Award;
  const isSelectedEarned = selectedBadge && isEarned(selectedBadge);

  return (
    <div className="min-h-screen bg-white" data-testid="badges-page">
      <Navbar />
      
      <main className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8 md:py-12">
        <div className="mb-8">
          <h1 className="text-3xl md:text-4xl font-bold ">Mis Logros</h1>
          <p className="text-muted-foreground mt-2">
            {earnedCount} de {badges.length} badges completados
          </p>
        </div>

        {/* Summary card */}
        <Card className="mb-8">
          <CardContent className="p-6">
            <div className="flex flex-wrap gap-6 justify-center sm:justify-start">
              <div className="text-center">
                <div className="w-16 h-16 rounded-full bg-yellow-400 text-black flex items-center justify-center mx-auto mb-2">
                  <Award className="w-8 h-8" />
                </div>
                <p className="text-2xl font-bold ">{earnedCount}</p>
                <p className="text-xs text-muted-foreground uppercase tracking-wider">Completados</p>
              </div>
              <div className="text-center">
                <div className="w-16 h-16 rounded-full bg-white border-2 border-gray-200 flex items-center justify-center mx-auto mb-2">
                  <Lock className="w-8 h-8 text-muted-foreground" />
                </div>
                <p className="text-2xl font-bold ">{pendingCount}</p>
                <p className="text-xs text-muted-foreground uppercase tracking-wider">Pendientes</p>
              </div>
              <div className="text-center">
                <div className="w-16 h-16 rounded-full bg-muted flex items-center justify-center mx-auto mb-2">
                  <CheckCircle2 className="w-8 h-8 text-muted-foreground" />
                </div>
                <p className="text-2xl font-bold ">{user?.total_checkins || 0}</p>
                <p className="text-xs text-muted-foreground uppercase tracking-wider">Visitas</p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* All badges grid */}
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
          {badges.map((badge) => {
            const earned = isEarned(badge);
            const BadgeIcon = Icons[badge.icono] || Icons.Award;
            const isCustomIcon = badge.icono_tipo === "custom";
            const progress = getBadgeProgress(badge);
            
            return (
              <Card
                key={badge.badge_id}
                className={`cursor-pointer transition-all hover:shadow-lg ${
                  earned 
                    ? "bg-yellow-100 border-yellow-300 hover:bg-yellow-200" 
                    : "bg-white border-gray-200 hover:bg-gray-50"
                }`}
                onClick={() => setSelectedBadge(badge)}
                data-testid={`badge-card-${badge.badge_id}`}
              >
                <CardContent className="p-4 text-center">
                  <div className={`w-16 h-16 rounded-full mx-auto mb-3 flex items-center justify-center ${
                    earned 
                      ? "bg-yellow-400 text-black" 
                      : "bg-gray-100 text-gray-400"
                  }`}>
                    {isCustomIcon ? (
                      <img src={badge.icono} alt={badge.nombre} className="w-8 h-8 object-contain" />
                    ) : (
                      <BadgeIcon className="w-8 h-8" />
                    )}
                  </div>
                  <h3 className={`font-semibold text-sm mb-1 ${earned ? "text-black" : "text-gray-600"}`}>
                    {badge.nombre}
                  </h3>
                  {earned ? (
                    <span className="text-xs text-yellow-700 font-medium">
                      ✓ Completado
                    </span>
                  ) : (
                    <div className="mt-2">
                      <div className="w-full h-1.5 bg-gray-200 rounded-full overflow-hidden">
                        <div
                          className="h-full bg-black rounded-full transition-all"
                          style={{ width: `${progress}%` }}
                        />
                      </div>
                      <span className="text-xs text-muted-foreground mt-1 block">
                        {Math.round(progress)}%
                      </span>
                    </div>
                  )}
                </CardContent>
              </Card>
            );
          })}
        </div>

        {/* Badge detail dialog */}
        <Dialog open={!!selectedBadge} onOpenChange={() => setSelectedBadge(null)}>
          <DialogContent className="sm:max-w-md max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <div className="flex justify-center mb-4">
                <div
                  className={`w-24 h-24 rounded-full flex items-center justify-center ${
                    isSelectedEarned
                      ? "bg-yellow-400 text-black"
                      : "bg-gray-100 text-gray-400"
                  }`}
                >
                  {selectedBadge?.icono_tipo === "custom" ? (
                    <img src={selectedBadge?.icono} alt={selectedBadge?.nombre} className="w-12 h-12 object-contain" />
                  ) : (
                    <IconComponent className="w-12 h-12" strokeWidth={1.5} />
                  )}
                </div>
              </div>
              <DialogTitle className="text-center text-xl ">
                {selectedBadge?.nombre}
              </DialogTitle>
              <DialogDescription className="text-center">
                {selectedBadge?.descripcion}
              </DialogDescription>
            </DialogHeader>
            
            <div className="space-y-4 mt-4">
              {/* Requirement section */}
              <Card className={isSelectedEarned ? "bg-yellow-50 border-yellow-200" : "bg-gray-50"}>
                <CardContent className="p-4">
                  <p className="text-sm text-muted-foreground mb-1 text-center">Requisitos del logro</p>
                  <p className="font-medium text-center">{selectedBadge && getRequirementText(selectedBadge)}</p>
                </CardContent>
              </Card>
              
              {/* Progress for non-earned badges */}
              {selectedBadge && !isSelectedEarned && (
                <div>
                  <p className="text-sm text-muted-foreground mb-2 text-center">Tu progreso</p>
                  <div className="w-full h-3 bg-gray-200 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-black rounded-full transition-all duration-500"
                      style={{ width: `${getBadgeProgress(selectedBadge)}%` }}
                    />
                  </div>
                  <p className="text-xs text-muted-foreground text-center mt-2">
                    {Math.round(getBadgeProgress(selectedBadge))}% completado
                  </p>
                  {selectedBadge.requisito_tipo === "checkins" && (
                    <p className="text-xs text-center mt-1 text-muted-foreground">
                      {user?.total_checkins || 0} de {selectedBadge.requisito_valor} visitas
                    </p>
                  )}
                </div>
              )}

              {/* Earned date for completed badges */}
              {isSelectedEarned && (
                <Card className="bg-yellow-100 border-yellow-300">
                  <CardContent className="p-4 text-center">
                    <CheckCircle2 className="w-8 h-8 mx-auto mb-2 text-yellow-700" />
                    <p className="text-sm text-yellow-700 mb-1">¡Logro completado!</p>
                    <p className="font-medium text-yellow-800">
                      Obtenido el{" "}
                      {new Date(
                        userBadges.find((ub) => ub.badge_id === selectedBadge?.badge_id)?.earned_at
                      ).toLocaleDateString("es-MX", {
                        day: "numeric",
                        month: "long",
                        year: "numeric",
                      })}
                    </p>
                  </CardContent>
                </Card>
              )}
            </div>
          </DialogContent>
        </Dialog>
      </main>
    </div>
  );
}
