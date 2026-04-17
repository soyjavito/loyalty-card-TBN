import { useState, useEffect } from "react";
import Navbar from "../components/Navbar";
import { Card, CardContent } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "../components/ui/dialog";
import { Skeleton } from "../components/ui/skeleton";
import { Progress } from "../components/ui/progress";
import { toast } from "sonner";
import { Award, Lock, CheckCircle2, LayoutGrid, Tag } from "lucide-react";
import * as Icons from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const DIFICULTAD_INFO = {
  "1": { label: "Facil", color: "bg-green-100 text-green-800 border-green-200", accent: "bg-green-400", textClass: "text-green-800",
    iconBg: "#22c55e", iconBgMuted: "#dcfce7", cardBg: "#f0fdf4", cardBorder: "#bbf7d0", earnedCardBg: "#dcfce7", textColor: "#166534", mutedText: "#4abe6a" },
  "2": { label: "Medio", color: "bg-yellow-100 text-yellow-800 border-yellow-200", accent: "bg-yellow-400", textClass: "text-yellow-800",
    iconBg: "#eab308", iconBgMuted: "#fef9c3", cardBg: "#fefce8", cardBorder: "#fde68a", earnedCardBg: "#fef08a", textColor: "#854d0e", mutedText: "#ca8a04" },
  "3": { label: "Dificil", color: "bg-orange-100 text-orange-800 border-orange-200", accent: "bg-orange-400", textClass: "text-orange-800",
    iconBg: "#f97316", iconBgMuted: "#ffedd5", cardBg: "#fff7ed", cardBorder: "#fed7aa", earnedCardBg: "#fed7aa", textColor: "#9a3412", mutedText: "#ea820a" },
  "4": { label: "Extremo", color: "bg-red-100 text-red-800 border-red-200", accent: "bg-red-500", textClass: "text-red-800",
    iconBg: "#ef4444", iconBgMuted: "#fee2e2", cardBg: "#fef2f2", cardBorder: "#fecaca", earnedCardBg: "#fecaca", textColor: "#991b1b", mutedText: "#dc5656" },
};

const REQUISITO_TEXT = {
  checkins: (v) => `Completar ${v} visitas`,
  racha: (v) => `${v} dias consecutivos`,
  individual: () => "Validación manual",
  progresivo: (v) => `Completar ${v} pasos`,
  acumulativo: (v) => `Acumular ${v} acciones`,
};

export default function BadgesPage() {
  const [user, setUser] = useState(null);
  const [badges, setBadges] = useState([]);
  const [userBadges, setUserBadges] = useState([]);
  const [badgeProgress, setBadgeProgress] = useState({});
  const [currentStreak, setCurrentStreak] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedBadge, setSelectedBadge] = useState(null);
  const [groupBy, setGroupBy] = useState("dificultad");
  const [condicionExpanded, setCondicionExpanded] = useState(false); // "dificultad" | "categoria"

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    const token = localStorage.getItem("session_token");
    const headers = token ? { Authorization: `Bearer ${token}` } : {};
    try {
      const userRes = await fetch(`${API}/auth/me`, { credentials: "include", headers });
      if (userRes.ok) {
        const userData = await userRes.json();
        setUser(userData);
        const [ubRes, progRes] = await Promise.all([
          fetch(`${API}/badges/user/${userData.user_id}`, { credentials: "include", headers }),
          fetch(`${API}/badges/my-progress`, { credentials: "include", headers }),
        ]);
        if (ubRes.ok) setUserBadges(await ubRes.json());
        if (progRes.ok) {
          const pData = await progRes.json();
          const map = {};
          (pData.progress || []).forEach(p => { map[p.badge_id] = p.current_progress; });
          setBadgeProgress(map);
          setCurrentStreak(pData.streak || 0);
        }
      }
      const bRes = await fetch(`${API}/badges/`, { credentials: "include", headers });
      if (bRes.ok) setBadges((await bRes.json()).filter(b => b.activo));
    } catch {
      toast.error("Error al cargar datos");
    } finally {
      setIsLoading(false);
    }
  };

  const isEarned = (badge) => userBadges.some((ub) => ub.badge_id === badge.badge_id);
  const earnedCount = badges.filter(b => isEarned(b)).length;

  const getBadgeProgress = (badge) => {
    if (isEarned(badge)) return 100;
    if (!user) return 0;
    const tipo = badge.requisito_tipo;
    const val = badge.requisito_valor || 1;
    if (tipo === "checkins") return Math.min((user.total_checkins / val) * 100, 100);
    if (tipo === "racha") {
      return Math.min((currentStreak / val) * 100, 100);
    }
    if (tipo === "acumulativo" || tipo === "progresivo") {
      const p = badgeProgress[badge.badge_id] || 0;
      return Math.min((p / val) * 100, 100);
    }
    return 0;
  };

  const getProgressText = (badge) => {
    if (isEarned(badge)) return null;
    const tipo = badge.requisito_tipo;
    const val = badge.requisito_valor || 1;
    if (tipo === "checkins") return `${user?.total_checkins || 0} / ${val} visitas`;
    if (tipo === "acumulativo" || tipo === "progresivo") {
      const p = badgeProgress[badge.badge_id] || 0;
      return `${p} / ${val}`;
    }
    if (tipo === "racha") return `${currentStreak} / ${val} dias`;
    if (tipo === "individual") return "Pendiente de validación";
    return "";
  };

  const getReqText = (b) => (REQUISITO_TEXT[b.requisito_tipo] || (() => ""))(b.requisito_valor);

  // Sort badges: in-progress first, then not started, then completed, then by family
  const sortBadges = (badgeList) => {
    return [...badgeList].sort((a, b) => {
      const aEarned = isEarned(a);
      const bEarned = isEarned(b);
      const aProgress = badgeProgress[a.badge_id] || 0;
      const bProgress = badgeProgress[b.badge_id] || 0;
      const aInProgress = !aEarned && aProgress > 0;
      const bInProgress = !bEarned && bProgress > 0;
      const aNotStarted = !aEarned && aProgress === 0;
      const bNotStarted = !bEarned && bProgress === 0;

      // 1. In progress first
      if (aInProgress && !bInProgress) return -1;
      if (!aInProgress && bInProgress) return 1;
      // 2. Not started
      if (aNotStarted && !bNotStarted) return -1;
      if (!aNotStarted && bNotStarted) return 1;
      // 3. Completed last (both earned at this point)
      // 4. Within same status, sort by family
      const aFam = a.familia_nombre || "zzz";
      const bFam = b.familia_nombre || "zzz";
      return aFam.localeCompare(bFam);
    });
  };

  // Grouping logic
  const getGroups = () => {
    if (groupBy === "dificultad") {
      const groups = {};
      ["1", "2", "3", "4"].forEach(d => { groups[d] = []; });
      badges.forEach(b => {
        const d = String(b.dificultad || "1");
        if (!groups[d]) groups[d] = [];
        groups[d].push(b);
      });
      return Object.entries(groups)
        .filter(([, items]) => items.length > 0)
        .map(([key, items]) => ({
          key,
          label: DIFICULTAD_INFO[key]?.label || key,
          color: DIFICULTAD_INFO[key]?.color || "",
          accent: DIFICULTAD_INFO[key]?.accent || "bg-gray-400",
          badges: sortBadges(items),
        }));
    }
    // Group by category
    const catMap = {};
    const noCat = [];
    badges.forEach(b => {
      const catName = b.categoria_nombre || "";
      if (!catName) { noCat.push(b); return; }
      if (!catMap[catName]) catMap[catName] = [];
      catMap[catName].push(b);
    });
    const groups = Object.entries(catMap).map(([name, items]) => ({
      key: name, label: name, color: "bg-blue-50 text-blue-800 border-blue-200", accent: "bg-blue-400", badges: sortBadges(items),
    }));
    if (noCat.length > 0) groups.push({ key: "_none", label: "Sin categoria", color: "bg-muted text-muted-foreground", accent: "bg-gray-400", badges: sortBadges(noCat) });
    return groups;
  };

  const groups = getGroups();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-white"><Navbar />
        <main className="max-w-5xl mx-auto px-4 py-8">
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
            {[...Array(8)].map((_, i) => <Skeleton key={i} className="aspect-square rounded-xl" />)}
          </div>
        </main>
      </div>
    );
  }

  const selEarned = selectedBadge && isEarned(selectedBadge);

  return (
    <div className="min-h-screen bg-white" data-testid="badges-page">
      <Navbar />
      <main className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8 md:py-12">
        {/* Header */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-8">
          <div>
            <h1 className="text-3xl md:text-4xl font-bold">Mis Logros</h1>
            <p className="text-muted-foreground mt-1">{earnedCount} de {badges.length} badges completados</p>
          </div>
          <div className="flex gap-2">
            <Button
              size="sm" variant={groupBy === "dificultad" ? "default" : "outline"}
              className="rounded-full" onClick={() => setGroupBy("dificultad")}
              data-testid="group-by-dificultad-btn"
            >
              <LayoutGrid className="w-4 h-4 mr-1" /> Dificultad
            </Button>
            <Button
              size="sm" variant={groupBy === "categoria" ? "default" : "outline"}
              className="rounded-full" onClick={() => setGroupBy("categoria")}
              data-testid="group-by-categoria-btn"
            >
              <Tag className="w-4 h-4 mr-1" /> Categoria
            </Button>
          </div>
        </div>

        {/* Summary */}
        <Card className="mb-8">
          <CardContent className="p-6">
            <div className="flex flex-wrap gap-6 justify-center sm:justify-start">
              <div className="text-center">
                <div className="w-16 h-16 rounded-full bg-yellow-400 text-black flex items-center justify-center mx-auto mb-2"><Award className="w-8 h-8" /></div>
                <p className="text-2xl font-bold">{earnedCount}</p>
                <p className="text-xs text-muted-foreground uppercase tracking-wider">Completados</p>
              </div>
              <div className="text-center">
                <div className="w-16 h-16 rounded-full bg-white border-2 border-gray-200 flex items-center justify-center mx-auto mb-2"><Lock className="w-8 h-8 text-muted-foreground" /></div>
                <p className="text-2xl font-bold">{badges.length - earnedCount}</p>
                <p className="text-xs text-muted-foreground uppercase tracking-wider">Pendientes</p>
              </div>
              <div className="text-center">
                <div className="w-16 h-16 rounded-full bg-muted flex items-center justify-center mx-auto mb-2"><CheckCircle2 className="w-8 h-8 text-muted-foreground" /></div>
                <p className="text-2xl font-bold">{user?.total_checkins || 0}</p>
                <p className="text-xs text-muted-foreground uppercase tracking-wider">Visitas</p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Grouped badges */}
        {groups.map((group) => (
          <div key={group.key} className="mb-10" data-testid={`badge-group-${group.key}`}>
            <div className="flex items-center gap-3 mb-4">
              <div className={`w-3 h-3 rounded-full ${group.accent}`} />
              <h2 className="text-lg font-bold">{group.label}</h2>
              <span className="text-sm text-muted-foreground">({group.badges.length})</span>
            </div>
            <div className="grid grid-cols-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-2 sm:gap-4">
              {group.badges.map((badge) => {
                const earned = isEarned(badge);
                const BadgeIcon = Icons[badge.icono] || Icons.Award;
                const isCustomIcon = badge.icono_tipo === "custom";
                const progress = getBadgeProgress(badge);
                const dif = DIFICULTAD_INFO[String(badge.dificultad)] || DIFICULTAD_INFO["1"];
                return (
                  <Card
                    key={badge.badge_id}
                    className="cursor-pointer transition-all hover:shadow-lg overflow-hidden"
                    style={{
                      background: earned ? dif.earnedCardBg : "#ffffff",
                      borderColor: earned ? dif.cardBorder : "#e5e7eb",
                    }}
                    onClick={() => { setSelectedBadge(badge); setCondicionExpanded(false); }}
                    data-testid={`badge-card-${badge.badge_id}`}
                  >
                    <CardContent className="p-2.5 sm:p-4 text-center">
                      <div
                        className="w-11 h-11 sm:w-16 sm:h-16 rounded-full mx-auto mb-2 sm:mb-3 flex items-center justify-center"
                        style={{
                          background: earned ? dif.iconBg : "#f3f4f6",
                          color: earned ? "#fff" : "#9ca3af",
                        }}
                      >
                        {isCustomIcon ? <img src={badge.icono} alt={badge.nombre} className={`w-5 h-5 sm:w-8 sm:h-8 object-contain ${earned ? "" : "opacity-40 grayscale"}`} /> : <BadgeIcon className="w-5 h-5 sm:w-8 sm:h-8" />}
                      </div>
                      <h3 className="font-semibold text-xs sm:text-sm mb-1 truncate" style={{ color: earned ? dif.textColor : "#9ca3af" }}>{badge.nombre}</h3>
                      {earned ? (
                        <span className="text-[10px] sm:text-xs font-medium" style={{ color: dif.textColor }}>Completado</span>
                      ) : ["checkins", "racha", "acumulativo", "progresivo"].includes(badge.requisito_tipo) ? (
                        <div className="mt-1.5 sm:mt-2">
                          <div className="w-full h-1 sm:h-1.5 rounded-full overflow-hidden" style={{ background: "#e5e7eb" }}>
                            <div className="h-full rounded-full transition-all" style={{ width: `${progress}%`, background: dif.iconBg }} />
                          </div>
                          <span className="text-[10px] sm:text-xs mt-1 block text-gray-400 truncate">{getProgressText(badge)}</span>
                        </div>
                      ) : (
                        <span className="text-[10px] sm:text-xs mt-1 block text-gray-400">Pendiente</span>
                      )}
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          </div>
        ))}

        {badges.length === 0 && (
          <Card className="p-12 text-center">
            <Award className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
            <p className="text-lg font-medium">No hay badges disponibles</p>
          </Card>
        )}

        {/* Detail dialog */}
        <Dialog open={!!selectedBadge} onOpenChange={() => { setSelectedBadge(null); setCondicionExpanded(false); }}>
          <DialogContent className="sm:max-w-md max-h-[90vh] overflow-y-auto">
            {(() => {
              const selDif = DIFICULTAD_INFO[String(selectedBadge?.dificultad)] || DIFICULTAD_INFO["1"];
              const isManual = ["individual", "progresivo", "acumulativo"].includes(selectedBadge?.requisito_tipo);
              const showProgress = !selEarned && ["checkins", "racha", "acumulativo", "progresivo"].includes(selectedBadge?.requisito_tipo);
              const condicion = selectedBadge?.condicion || "";
              const condicionLong = condicion.length > 120;
              return (
                <>
                  {/* 1. Icon */}
                  <DialogHeader>
                    <div className="flex justify-center mb-4">
                      <div
                        className="w-24 h-24 rounded-full flex items-center justify-center"
                        style={{
                          background: selEarned ? selDif.iconBg : selDif.iconBgMuted,
                          color: selEarned ? "#fff" : selDif.mutedText,
                        }}
                      >
                        {selectedBadge?.icono_tipo === "custom" ? (
                          <img src={selectedBadge?.icono} alt="" className="w-12 h-12 object-contain" />
                        ) : (
                          (() => { const IC = Icons[selectedBadge?.icono] || Icons.Award; return <IC className="w-12 h-12" strokeWidth={1.5} />; })()
                        )}
                      </div>
                    </div>
                    {/* 2. Name */}
                    <DialogTitle className="text-center text-xl">{selectedBadge?.nombre}</DialogTitle>
                    {/* 3. Description */}
                    <DialogDescription className="text-center">{selectedBadge?.descripcion}</DialogDescription>
                  </DialogHeader>

                  <div className="space-y-4 mt-2">
                    {/* 4. Chips: difficulty + category */}
                    <div className="flex justify-center gap-2 flex-wrap">
                      <span className={`px-2.5 py-1 rounded-full text-xs font-medium ${selDif.color}`}>{selDif.label}</span>
                      {selectedBadge?.categoria_nombre && <span className="px-2.5 py-1 rounded-full text-xs bg-blue-50 text-blue-700">{selectedBadge.categoria_nombre}</span>}
                      {selectedBadge?.familia_nombre && <span className="px-2.5 py-1 rounded-full text-xs bg-purple-50 text-purple-700">{selectedBadge.familia_nombre}</span>}
                    </div>

                    {/* 5. Condition box */}
                    {condicion && (
                      <Card className="bg-muted/50">
                        <CardContent className="p-4">
                          <p className="text-xs text-muted-foreground uppercase tracking-wider mb-1.5">Condicion</p>
                          <p className={`text-sm leading-relaxed ${!condicionExpanded && condicionLong ? "line-clamp-3" : ""}`}>
                            {condicion}
                          </p>
                          {condicionLong && (
                            <button
                              className="text-xs font-medium mt-1.5 underline underline-offset-2"
                              onClick={(e) => { e.stopPropagation(); setCondicionExpanded(!condicionExpanded); }}
                            >
                              {condicionExpanded ? "Ver menos" : "Leer mas"}
                            </button>
                          )}
                        </CardContent>
                      </Card>
                    )}

                    {/* 6. Validation type */}
                    <p className="text-sm text-center">
                      <span className="text-muted-foreground">Validación: </span>
                      <span className="font-medium">{isManual ? "Manual" : "Automatica"}</span>
                    </p>

                    {/* 7a. Completed badge */}
                    {selEarned && (
                      <Card style={{ background: selDif.earnedCardBg, borderColor: selDif.cardBorder }}>
                        <CardContent className="p-4 text-center">
                          <CheckCircle2 className="w-8 h-8 mx-auto mb-2" style={{ color: selDif.iconBg }} />
                          <p className="text-sm mb-1" style={{ color: selDif.textColor }}>Logro completado!</p>
                          <p className="font-medium" style={{ color: selDif.textColor }}>
                            Obtenido el {new Date(userBadges.find(ub => ub.badge_id === selectedBadge?.badge_id)?.earned_at).toLocaleDateString("es-MX", { day: "numeric", month: "long", year: "numeric" })}
                          </p>
                        </CardContent>
                      </Card>
                    )}

                    {/* 7b. Progress bar for accumulative types only */}
                    {showProgress && (
                      <div>
                        <p className="text-sm text-muted-foreground mb-2 text-center">Tu progreso</p>
                        <div className="w-full h-3 rounded-full overflow-hidden" style={{ background: selDif.cardBorder }}>
                          <div className="h-full rounded-full transition-all duration-500" style={{ width: `${getBadgeProgress(selectedBadge)}%`, background: selDif.iconBg }} />
                        </div>
                        <p className="text-xs text-muted-foreground text-center mt-2">{getProgressText(selectedBadge)}</p>
                      </div>
                    )}
                  </div>
                </>
              );
            })()}
          </DialogContent>
        </Dialog>
      </main>
    </div>
  );
}
