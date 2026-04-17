import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import { Card, CardContent } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Skeleton } from "../components/ui/skeleton";
import { Progress } from "../components/ui/progress";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "../components/ui/dialog";
import { ArrowLeft, Crown, TrendingUp, Shield } from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function MiMembresia() {
  const navigate = useNavigate();
  const [user, setUser] = useState(null);
  const [levels, setLevels] = useState([]);
  const [config, setConfig] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedLevel, setSelectedLevel] = useState(null);

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    const token = localStorage.getItem("session_token");
    const headers = token ? { Authorization: `Bearer ${token}` } : {};
    try {
      const [userRes, levelsRes, configRes] = await Promise.all([
        fetch(`${API}/auth/me`, { credentials: "include", headers }),
        fetch(`${API}/levels/`, { credentials: "include", headers }),
        fetch(`${API}/config/`, { credentials: "include", headers }),
      ]);
      if (userRes.ok) setUser(await userRes.json());
      if (levelsRes.ok) setLevels(await levelsRes.json());
      if (configRes.ok) setConfig(await configRes.json());
    } catch {
      console.error("Error fetching data");
    } finally {
      setIsLoading(false);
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

  const currentLevel = getCurrentLevel();
  const nextLevel = getNextLevel();
  const checkinsPeriodo = user?.cycle_info?.checkins_periodo ?? user?.checkins_periodo ?? 0;

  const getProgressToNextLevel = () => {
    if (!nextLevel || !currentLevel) return 100;
    const currentMin = currentLevel.min_checkins;
    const nextMin = nextLevel.min_checkins;
    if (nextMin === currentMin) return 100;
    const progress = ((checkinsPeriodo - currentMin) / (nextMin - currentMin)) * 100;
    return Math.min(Math.max(progress, 0), 100);
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-white"><Navbar />
        <main className="max-w-3xl mx-auto px-4 py-8 space-y-4">
          <Skeleton className="h-12 w-48 rounded-lg" />
          <Skeleton className="h-48 rounded-xl" />
          <Skeleton className="h-64 rounded-xl" />
        </main>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-white" data-testid="mi-membresia-page">
      <Navbar />
      <main className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="flex items-center gap-4 mb-8">
          <Button variant="ghost" size="icon" className="rounded-full" onClick={() => navigate("/dashboard")} data-testid="membresia-back-btn">
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div>
            <h1 className="text-3xl font-bold">Mi TBN Rewards</h1>
            <p className="text-muted-foreground">Detalles de tu nivel actual</p>
          </div>
        </div>

        {/* Current Level Card */}
        {currentLevel && (
          <Card className="overflow-hidden mb-6" data-testid="current-level-card">
            <div
              className="p-6"
              style={{
                background: currentLevel.color_bg,
                borderBottom: `2px solid ${currentLevel.color_border}`,
              }}
            >
              <p className="text-sm font-medium opacity-70" style={{ color: currentLevel.color_text }}>
                Tu nivel actual
              </p>
              <h2 className="text-2xl font-bold" style={{ color: currentLevel.color_text }}>
                {currentLevel.nombre}
              </h2>
            </div>
            <CardContent className="p-5 space-y-4">
              {/* Stats */}
              <div className="grid grid-cols-3 gap-4">
                <div className="text-center p-3 bg-muted/50 rounded-lg">
                  <p className="text-2xl font-bold">{checkinsPeriodo}</p>
                  <p className="text-xs text-muted-foreground">Período actual</p>
                </div>
                <div className="text-center p-3 bg-muted/50 rounded-lg">
                  <p className="text-2xl font-bold">{user?.total_checkins || 0}</p>
                  <p className="text-xs text-muted-foreground">Visitas totales</p>
                </div>
                <div className="text-center p-3 bg-muted/50 rounded-lg">
                  <p className="text-2xl font-bold">{currentLevel.checkins_requeridos || 4}</p>
                  <p className="text-xs text-muted-foreground">Req. mantener</p>
                </div>
              </div>

              {/* Retention info */}
              {config && (
                <p className="text-xs text-muted-foreground text-center">
                  Necesitas {currentLevel.checkins_requeridos || 4} visitas en este período para mantener tu nivel {currentLevel.nombre}.
                </p>
              )}
            </CardContent>
          </Card>
        )}

        {/* Progress to next level */}
        {nextLevel && (
          <Card className="mb-6" data-testid="next-level-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-2 mb-2">
                <TrendingUp className="w-4 h-4" />
                <h3 className="font-semibold text-sm">
                  {nextLevel.min_checkins - checkinsPeriodo > 0
                    ? `${nextLevel.min_checkins - checkinsPeriodo} visitas más para ser ${nextLevel.nombre}`
                    : `¡Ya alcanzaste los requisitos para ${nextLevel.nombre}!`}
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
                <span>{checkinsPeriodo} visitas</span>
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

        {/* All levels overview */}
        <Card className="mb-6" data-testid="all-levels-card">
          <CardContent className="p-5">
            <div className="flex items-center gap-2 mb-4">
              <Shield className="w-5 h-5" />
              <h3 className="font-semibold">Niveles del programa</h3>
            </div>
            <div className="space-y-3">
              {levels.map((level) => {
                const isCurrent = level.orden === user?.nivel_actual;
                return (
                  <div
                    key={level.level_id}
                    className={`flex items-center gap-3 p-3 rounded-lg transition-colors cursor-pointer ${isCurrent ? "bg-muted ring-1 ring-black/10" : "hover:bg-muted/30"}`}
                    data-testid={`level-row-${level.level_id}`}
                    onClick={() => setSelectedLevel(level)}
                  >
                    <div
                      className="w-10 h-10 rounded-lg shrink-0"
                      style={{ background: level.color_bg, border: `1px solid ${level.color_border}` }}
                    />
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <p className="font-medium text-sm">{level.nombre}</p>
                        {isCurrent && (
                          <span className="text-[10px] bg-black text-white px-2 py-0.5 rounded-full">Actual</span>
                        )}
                      </div>
                      <p className="text-xs text-muted-foreground">
                        Min. {level.min_checkins} visitas
                      </p>
                    </div>
                  </div>
                );
              })}
            </div>
          </CardContent>
        </Card>

        {/* Benefits of current level */}
        {currentLevel?.beneficios && (
          <Card data-testid="beneficios-card">
            <CardContent className="p-5">
              <div className="flex items-center gap-2 mb-4">
                <Crown className="w-5 h-5" />
                <h3 className="font-semibold">Beneficios de {currentLevel.nombre}</h3>
              </div>
              <div
                className="rich-text-content prose prose-sm max-w-none text-muted-foreground [&_ul]:list-disc [&_ul]:pl-5 [&_ol]:list-decimal [&_ol]:pl-5 [&_p]:mb-2 [&_h1]:text-lg [&_h1]:font-bold [&_h2]:text-base [&_h2]:font-semibold [&_h3]:text-sm [&_h3]:font-semibold [&_strong]:text-foreground [&_a]:text-blue-600 [&_a]:underline"
                dangerouslySetInnerHTML={{ __html: currentLevel.beneficios.replace(/&nbsp;/g, ' ') }}
                data-testid="beneficios-content"
              />
            </CardContent>
          </Card>
        )}

        {!currentLevel?.beneficios && (
          <Card data-testid="beneficios-card">
            <CardContent className="p-5">
              <div className="flex items-center gap-2 mb-4">
                <Crown className="w-5 h-5" />
                <h3 className="font-semibold">Beneficios</h3>
              </div>
              <p className="text-sm text-muted-foreground text-center py-4">
                Los beneficios de tu nivel aún no han sido configurados.
              </p>
            </CardContent>
          </Card>
        )}

        {/* Level benefits popup */}
        <Dialog open={!!selectedLevel} onOpenChange={(open) => !open && setSelectedLevel(null)}>
          <DialogContent className="max-w-md" data-testid="level-benefits-dialog">
            <DialogHeader>
              <div
                className="h-20 -mx-6 -mt-6 mb-4 flex items-center px-6 rounded-t-lg"
                style={{
                  background: selectedLevel?.color_bg,
                  borderBottom: `2px solid ${selectedLevel?.color_border}`,
                }}
              >
                <DialogTitle style={{ color: selectedLevel?.color_text }} className="text-xl">
                  {selectedLevel?.nombre}
                </DialogTitle>
              </div>
            </DialogHeader>
            {selectedLevel?.beneficios ? (
              <div
                className="rich-text-content prose prose-sm max-w-none [&_ul]:list-disc [&_ul]:pl-5 [&_ol]:list-decimal [&_ol]:pl-5 [&_p]:mb-2 [&_h1]:text-lg [&_h1]:font-bold [&_h2]:text-base [&_h2]:font-semibold [&_h3]:text-sm [&_h3]:font-semibold [&_strong]:text-foreground [&_a]:text-blue-600 [&_a]:underline"
                dangerouslySetInnerHTML={{ __html: selectedLevel.beneficios.replace(/&nbsp;/g, ' ') }}
                data-testid="level-benefits-content"
              />
            ) : (
              <p className="text-sm text-muted-foreground text-center py-4">
                Los beneficios de este nivel aún no han sido configurados.
              </p>
            )}
          </DialogContent>
        </Dialog>
      </main>
    </div>
  );
}
