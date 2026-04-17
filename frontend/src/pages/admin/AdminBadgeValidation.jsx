import { useState, useEffect } from "react";
import Navbar from "../../components/Navbar";
import { Card, CardContent } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
import { Input } from "../../components/ui/input";
import { Label } from "../../components/ui/label";
import { Progress } from "../../components/ui/progress";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
  DialogDescription,
} from "../../components/ui/dialog";
import { toast } from "sonner";
import { Search, Award, CheckCircle2, User, Plus, AlertCircle } from "lucide-react";
import * as Icons from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const DIFICULTAD_MAP = {
  "1": { label: "Facil", color: "bg-green-100 text-green-800" },
  "2": { label: "Medio", color: "bg-yellow-100 text-yellow-800" },
  "3": { label: "Dificil", color: "bg-orange-100 text-orange-800" },
  "4": { label: "Extremo", color: "bg-red-100 text-red-800" },
};

export default function AdminBadgeValidation() {
  const [badges, setBadges] = useState([]);
  const [users, setUsers] = useState([]);
  const [userBadgeProgress, setUserBadgeProgress] = useState({});
  const [userEarnedBadges, setUserEarnedBadges] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showValidateDialog, setShowValidateDialog] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const [selectedBadge, setSelectedBadge] = useState(null);
  const [selectedUser, setSelectedUser] = useState(null);
  const [badgeSearch, setBadgeSearch] = useState("");
  const [userSearch, setUserSearch] = useState("");
  const [accionesAmount, setAccionesAmount] = useState(1);

  useEffect(() => { fetchData(); }, []);

  const authHeaders = () => {
    const t = localStorage.getItem("session_token");
    return t ? { Authorization: `Bearer ${t}` } : {};
  };

  const fetchData = async () => {
    try {
      const [bRes, uRes] = await Promise.all([
        fetch(`${API}/badges/`, { credentials: "include", headers: authHeaders() }),
        fetch(`${API}/users/?tipo=alumnos`, { credentials: "include", headers: authHeaders() }),
      ]);
      if (bRes.ok) {
        const data = await bRes.json();
        // Only show manually-validatable badges (exclude auto types)
        setBadges(data.filter(b => b.activo && ["individual", "progresivo", "acumulativo"].includes(b.requisito_tipo)));
      }
      if (uRes.ok) setUsers(await uRes.json());
    } catch {
      toast.error("Error al cargar datos");
    } finally {
      setIsLoading(false);
    }
  };

  const handleOpenValidate = () => {
    setSelectedBadge(null);
    setSelectedUser(null);
    setBadgeSearch("");
    setUserSearch("");
    setAccionesAmount(1);
    setUserBadgeProgress({});
    setUserEarnedBadges([]);
    setShowValidateDialog(true);
  };

  const handleSelectUser = async (user) => {
    setSelectedUser(user);
    try {
      const [progRes, earnedRes] = await Promise.all([
        fetch(`${API}/badges/user/${user.user_id}/progress`, { credentials: "include", headers: authHeaders() }),
        fetch(`${API}/badges/user/${user.user_id}`, { credentials: "include", headers: authHeaders() }),
      ]);
      if (progRes.ok) {
        const data = await progRes.json();
        const map = {};
        data.forEach(p => { map[p.badge_id] = p; });
        setUserBadgeProgress(map);
      }
      if (earnedRes.ok) {
        setUserEarnedBadges(await earnedRes.json());
      }
    } catch {}
  };

  const handleValidate = async () => {
    if (!selectedBadge || !selectedUser) return;
    setIsSubmitting(true);

    try {
      const body = {
        user_id: selectedUser.user_id,
        badge_id: selectedBadge.badge_id,
      };
      if (selectedBadge.requisito_tipo === "acumulativo") {
        body.amount = accionesAmount;
      }

      const response = await fetch(`${API}/badges/validate`, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...authHeaders() },
        credentials: "include",
        body: JSON.stringify(body),
      });

      let data = null;
      try {
        const text = await response.text();
        data = JSON.parse(text);
      } catch {
        // body may already be consumed by interceptor
      }

      if (response.ok) {
        if (data?.badge_earned) {
          toast.success(`Badge "${selectedBadge.nombre}" completado y otorgado a ${selectedUser.nombre}!`);
        } else if (data) {
          toast.success(`Validación registrada. Progreso: ${data.current_progress}/${data.required}`);
        } else {
          toast.success("Validación registrada");
        }
        setShowValidateDialog(false);
        fetchData();
      } else {
        const msg = data?.detail || (response.status === 400 && selectedBadge.categoria_id
          ? "Solo 1 reto por categoria al dia. Intenta mañana."
          : "Error al validar badge");
        toast.error(msg);
      }
    } catch {
      toast.error("Error de conexión");
    } finally {
      setIsSubmitting(false);
    }
  };

  const filteredBadges = badges.filter((b) =>
    b.nombre.toLowerCase().includes(badgeSearch.toLowerCase()) ||
    b.descripcion.toLowerCase().includes(badgeSearch.toLowerCase())
  );

  const filteredUsers = users.filter((u) =>
    u.nombre?.toLowerCase().includes(userSearch.toLowerCase()) ||
    u.apellido?.toLowerCase().includes(userSearch.toLowerCase()) ||
    u.email?.toLowerCase().includes(userSearch.toLowerCase()) ||
    u.numero_socio?.toLowerCase().includes(userSearch.toLowerCase())
  );

  const isAlreadyEarned = selectedBadge && selectedUser && userEarnedBadges.some(ub => ub.badge_id === selectedBadge?.badge_id);

  return (
    <div className="min-h-screen bg-white" data-testid="admin-badge-validation-page">
      <Navbar />
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-bold">Validar Badges</h1>
            <p className="text-muted-foreground">Otorga badges manualmente a los alumnos</p>
          </div>
          <Button className="rounded-full" onClick={handleOpenValidate} data-testid="validate-badge-btn">
            <Award className="w-4 h-4 mr-2" />
            Validar Badge
          </Button>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
          <Card>
            <CardContent className="p-4 flex items-center gap-4">
              <div className="w-12 h-12 rounded-full bg-black/5 flex items-center justify-center"><Award className="w-6 h-6" /></div>
              <div>
                <p className="text-2xl font-bold">{badges.length}</p>
                <p className="text-sm text-muted-foreground">Badges manuales activos</p>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 flex items-center gap-4">
              <div className="w-12 h-12 rounded-full bg-black/5 flex items-center justify-center"><User className="w-6 h-6" /></div>
              <div>
                <p className="text-2xl font-bold">{users.length}</p>
                <p className="text-sm text-muted-foreground">Alumnos</p>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 flex items-center gap-4">
              <div className="w-12 h-12 rounded-full bg-black/5 flex items-center justify-center"><CheckCircle2 className="w-6 h-6" /></div>
              <div>
                <p className="text-2xl font-bold">{badges.filter(b => b.requisito_tipo === "individual").length}</p>
                <p className="text-sm text-muted-foreground">Retos individuales</p>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Badges table */}
        <Card>
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b">
                    <th className="p-3 text-left font-medium">Badge</th>
                    <th className="p-3 text-left font-medium">Tipo</th>
                    <th className="p-3 text-left font-medium">Dificultad</th>
                    <th className="p-3 text-left font-medium">Categoria</th>
                    <th className="p-3 text-left font-medium">Requisito</th>
                  </tr>
                </thead>
                <tbody>
                  {badges.map((badge) => {
                    const IC = Icons[badge.icono] || Icons.Award;
                    const isCustomIcon = badge.icono_tipo === "custom";
                    const dif = DIFICULTAD_MAP[String(badge.dificultad)] || DIFICULTAD_MAP["1"];
                    return (
                      <tr key={badge.badge_id} className="border-b last:border-0" data-testid={`badge-row-${badge.badge_id}`}>
                        <td className="p-3">
                          <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-full bg-black text-white flex items-center justify-center overflow-hidden shrink-0">
                              {isCustomIcon ? <img src={badge.icono} alt="" className="w-6 h-6 object-contain" /> : <IC className="w-5 h-5" />}
                            </div>
                            <span className="font-medium">{badge.nombre}</span>
                          </div>
                        </td>
                        <td className="p-3"><span className="px-2 py-1 rounded-full bg-muted text-xs capitalize">{badge.requisito_tipo}</span></td>
                        <td className="p-3"><span className={`px-2 py-1 rounded-full text-xs font-medium ${dif.color}`}>{dif.label}</span></td>
                        <td className="p-3 text-muted-foreground">{badge.categoria_nombre || "-"}</td>
                        <td className="p-3">{badge.requisito_valor}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>

        {/* Validate Dialog */}
        <Dialog open={showValidateDialog} onOpenChange={setShowValidateDialog}>
          <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Validar Badge</DialogTitle>
              <DialogDescription>Selecciona un reto y un alumno para validar</DialogDescription>
            </DialogHeader>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 my-4">
              {/* Badge selection */}
              <div className="space-y-4">
                <Label className="text-base font-semibold">1. Seleccionar Reto</Label>
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                  <Input placeholder="Buscar reto..." className="pl-10" value={badgeSearch} onChange={(e) => setBadgeSearch(e.target.value)} data-testid="badge-search-input" />
                </div>
                <div className="border rounded-lg max-h-60 overflow-y-auto">
                  {filteredBadges.length === 0 ? (
                    <p className="p-4 text-center text-muted-foreground">No hay retos manuales</p>
                  ) : (
                    filteredBadges.map((badge) => {
                      const IC = Icons[badge.icono] || Icons.Award;
                      const isCustomIcon = badge.icono_tipo === "custom";
                      const isSelected = selectedBadge?.badge_id === badge.badge_id;
                      const dif = DIFICULTAD_MAP[String(badge.dificultad)] || DIFICULTAD_MAP["1"];
                      return (
                        <button key={badge.badge_id} className={`w-full p-3 flex items-center gap-3 hover:bg-muted/50 transition-colors border-b last:border-b-0 text-left ${isSelected ? "bg-black text-white hover:bg-black" : ""}`} onClick={() => setSelectedBadge(badge)} data-testid={`select-badge-${badge.badge_id}`}>
                          <div className={`w-10 h-10 rounded-full flex items-center justify-center overflow-hidden shrink-0 ${isSelected ? "bg-white text-black" : "bg-black text-white"}`}>
                            {isCustomIcon ? <img src={badge.icono} alt="" className="w-6 h-6 object-contain" /> : <IC className="w-5 h-5" />}
                          </div>
                          <div className="min-w-0 flex-1">
                            <div className="flex items-center gap-2">
                              <p className="font-medium truncate">{badge.nombre}</p>
                              <span className={`px-1.5 py-0.5 rounded text-[10px] font-medium shrink-0 ${isSelected ? "bg-white/20 text-white" : dif.color}`}>{dif.label}</span>
                            </div>
                            <p className={`text-xs truncate ${isSelected ? "text-white/70" : "text-muted-foreground"}`}>{badge.requisito_tipo} | {badge.categoria_nombre || "Sin cat."}</p>
                          </div>
                        </button>
                      );
                    })
                  )}
                </div>
              </div>

              {/* User selection */}
              <div className="space-y-4">
                <Label className="text-base font-semibold">2. Seleccionar Alumno</Label>
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                  <Input placeholder="Buscar alumno..." className="pl-10" value={userSearch} onChange={(e) => setUserSearch(e.target.value)} data-testid="user-search-input" />
                </div>
                <div className="border rounded-lg max-h-60 overflow-y-auto">
                  {filteredUsers.length === 0 ? (
                    <p className="p-4 text-center text-muted-foreground">No hay alumnos</p>
                  ) : (
                    filteredUsers.map((user) => {
                      const isSelected = selectedUser?.user_id === user.user_id;
                      return (
                        <button key={user.user_id} className={`w-full p-3 flex items-center gap-3 hover:bg-muted/50 transition-colors border-b last:border-b-0 text-left ${isSelected ? "bg-black text-white hover:bg-black" : ""}`} onClick={() => handleSelectUser(user)} data-testid={`select-user-${user.user_id}`}>
                          <div className={`w-10 h-10 rounded-full flex items-center justify-center shrink-0 ${isSelected ? "bg-white text-black" : "bg-muted"}`}><User className="w-5 h-5" /></div>
                          <div>
                            <p className="font-medium">{user.nombre} {user.apellido}</p>
                            <p className={`text-xs ${isSelected ? "text-white/70" : "text-muted-foreground"}`}>{user.numero_socio} | {user.email}</p>
                          </div>
                        </button>
                      );
                    })
                  )}
                </div>
              </div>
            </div>

            {/* Already earned warning */}
            {isAlreadyEarned && (
              <Card className="bg-yellow-50 border-yellow-200">
                <CardContent className="p-4 flex items-center gap-3">
                  <AlertCircle className="w-5 h-5 text-yellow-600 shrink-0" />
                  <p className="text-sm text-yellow-800">Este alumno ya tiene este badge.</p>
                </CardContent>
              </Card>
            )}

            {/* Acumulativo input */}
            {selectedBadge?.requisito_tipo === "acumulativo" && selectedUser && !isAlreadyEarned && (
              <Card className="bg-blue-50 border-blue-200">
                <CardContent className="p-4">
                  <Label className="text-sm font-semibold mb-3 block flex items-center gap-2"><Plus className="w-4 h-4" />3. Registrar Acciones</Label>
                  {userBadgeProgress[selectedBadge.badge_id] && (
                    <div className="mb-4">
                      <div className="flex justify-between text-sm mb-1">
                        <span>Progreso actual</span>
                        <span className="font-medium">{userBadgeProgress[selectedBadge.badge_id].current_progress} / {selectedBadge.requisito_valor}</span>
                      </div>
                      <Progress value={(userBadgeProgress[selectedBadge.badge_id].current_progress / selectedBadge.requisito_valor) * 100} className="h-2" />
                    </div>
                  )}
                  <div className="flex items-center gap-4">
                    <div className="flex-1">
                      <Label className="text-xs text-muted-foreground mb-1 block">Cantidad a sumar</Label>
                      <Input type="number" min="1" value={accionesAmount} onChange={(e) => setAccionesAmount(Math.max(1, parseInt(e.target.value) || 1))} className="text-lg font-bold text-center" data-testid="acciones-amount-input" />
                    </div>
                    <div className="text-center">
                      <p className="text-xs text-muted-foreground">Nuevo progreso</p>
                      <p className="text-xl font-bold text-blue-600">
                        {(userBadgeProgress[selectedBadge.badge_id]?.current_progress || 0) + accionesAmount} / {selectedBadge.requisito_valor}
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Progresivo progress */}
            {selectedBadge?.requisito_tipo === "progresivo" && selectedUser && !isAlreadyEarned && (
              <Card className="bg-purple-50 border-purple-200">
                <CardContent className="p-4">
                  <Label className="text-sm font-semibold mb-3 block">Progreso (cada validación suma 1 paso)</Label>
                  <div className="flex justify-between text-sm mb-1">
                    <span>Pasos completados</span>
                    <span className="font-medium">{userBadgeProgress[selectedBadge.badge_id]?.current_progress || 0} / {selectedBadge.requisito_valor}</span>
                  </div>
                  <Progress value={((userBadgeProgress[selectedBadge.badge_id]?.current_progress || 0) / selectedBadge.requisito_valor) * 100} className="h-2" />
                </CardContent>
              </Card>
            )}

            {/* Summary */}
            {(selectedBadge || selectedUser) && (
              <Card className="bg-muted">
                <CardContent className="p-4">
                  <Label className="text-sm font-semibold mb-2 block">Resumen</Label>
                  <div className="flex items-center gap-2 flex-wrap">
                    {selectedBadge && (
                      <span className="px-3 py-1 bg-black text-white rounded-full text-sm flex items-center gap-2"><Award className="w-4 h-4" />{selectedBadge.nombre}</span>
                    )}
                    {selectedBadge && selectedUser && <span className="text-muted-foreground">&rarr;</span>}
                    {selectedUser && (
                      <span className="px-3 py-1 bg-black text-white rounded-full text-sm flex items-center gap-2"><User className="w-4 h-4" />{selectedUser.nombre} {selectedUser.apellido}</span>
                    )}
                  </div>
                </CardContent>
              </Card>
            )}

            <DialogFooter>
              <Button variant="outline" onClick={() => setShowValidateDialog(false)}>Cancelar</Button>
              <Button onClick={handleValidate} disabled={!selectedBadge || !selectedUser || isAlreadyEarned || isSubmitting} data-testid="confirm-validate-badge-btn">
                <CheckCircle2 className="w-4 h-4 mr-2" />
                {isSubmitting ? "Validando..." : "Validar Badge"}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </main>
    </div>
  );
}
