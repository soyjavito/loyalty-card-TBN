import { useState, useEffect } from "react";
import Navbar from "../../components/Navbar";
import { Card, CardContent } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
import { Input } from "../../components/ui/input";
import { Label } from "../../components/ui/label";
import { Progress } from "../../components/ui/progress";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "../../components/ui/table";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
  DialogDescription,
} from "../../components/ui/dialog";
import { toast } from "sonner";
import { Search, Award, CheckCircle2, User, Plus } from "lucide-react";
import * as Icons from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function AdminBadgeValidation() {
  const [badges, setBadges] = useState([]);
  const [users, setUsers] = useState([]);
  const [userBadges, setUserBadges] = useState([]);
  const [userBadgeProgress, setUserBadgeProgress] = useState({});
  const [isLoading, setIsLoading] = useState(true);
  const [showValidateDialog, setShowValidateDialog] = useState(false);
  
  // Form state
  const [selectedBadge, setSelectedBadge] = useState(null);
  const [selectedUser, setSelectedUser] = useState(null);
  const [badgeSearch, setBadgeSearch] = useState("");
  const [userSearch, setUserSearch] = useState("");
  const [accionesAmount, setAccionesAmount] = useState(1);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    const token = localStorage.getItem("session_token");
    const headers = token ? { Authorization: `Bearer ${token}` } : {};

    try {
      // Fetch badges
      const badgesResponse = await fetch(`${API}/badges/`, {
        credentials: "include",
        headers,
      });
      if (badgesResponse.ok) {
        const data = await badgesResponse.json();
        setBadges(data.filter(b => b.activo));
      }

      // Fetch users (alumnos only)
      const usersResponse = await fetch(`${API}/users/?tipo=alumnos`, {
        credentials: "include",
        headers,
      });
      if (usersResponse.ok) {
        const data = await usersResponse.json();
        setUsers(data);
      }

      // Fetch all user_badges for recent validations
      // We'll build this from individual user queries
    } catch (error) {
      console.error("Error fetching data:", error);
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
    setShowValidateDialog(true);
  };

  // When user is selected, fetch their badge progress
  const handleSelectUser = async (user) => {
    setSelectedUser(user);
    
    const token = localStorage.getItem("session_token");
    const headers = token ? { Authorization: `Bearer ${token}` } : {};
    
    try {
      const response = await fetch(`${API}/badges/user/${user.user_id}/progress`, {
        credentials: "include",
        headers,
      });
      if (response.ok) {
        const data = await response.json();
        // Convert array to object for easy lookup
        const progressMap = {};
        data.forEach(p => {
          progressMap[p.badge_id] = p;
        });
        setUserBadgeProgress(progressMap);
      }
    } catch (error) {
      console.error("Error fetching badge progress:", error);
    }
  };

  const handleValidateBadge = async () => {
    if (!selectedBadge || !selectedUser) {
      toast.error("Selecciona un reto y un alumno");
      return;
    }

    const token = localStorage.getItem("session_token");
    
    // Check if it's "acciones_acumuladas" type
    if (selectedBadge.requisito_tipo === "acciones_acumuladas") {
      try {
        const response = await fetch(`${API}/badges/add-progress`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
          },
          credentials: "include",
          body: JSON.stringify({
            user_id: selectedUser.user_id,
            badge_id: selectedBadge.badge_id,
            amount: accionesAmount,
          }),
        });

        if (response.ok) {
          const data = await response.json();
          if (data.badge_earned) {
            toast.success(`¡Badge "${selectedBadge.nombre}" completado y otorgado a ${selectedUser.nombre}!`);
          } else {
            toast.success(`+${accionesAmount} acciones registradas. Progreso: ${data.current_progress}/${selectedBadge.requisito_valor}`);
          }
          setShowValidateDialog(false);
          setSelectedBadge(null);
          setSelectedUser(null);
          setAccionesAmount(1);
          fetchData();
        } else {
          const data = await response.json();
          toast.error(data.detail || "Error al registrar acciones");
        }
      } catch (error) {
        toast.error("Error de conexión");
      }
    } else {
      // Normal badge award
      try {
        const response = await fetch(`${API}/badges/award`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
          },
          credentials: "include",
          body: JSON.stringify({
            user_id: selectedUser.user_id,
            badge_id: selectedBadge.badge_id,
          }),
        });

        if (response.ok) {
          toast.success(`Badge "${selectedBadge.nombre}" otorgado a ${selectedUser.nombre} ${selectedUser.apellido}`);
          setShowValidateDialog(false);
          setSelectedBadge(null);
          setSelectedUser(null);
          fetchData();
        } else {
          const data = await response.json();
          toast.error(data.detail || "Error al otorgar badge");
        }
      } catch (error) {
        toast.error("Error de conexión");
      }
    }
  };

  const filteredBadges = badges.filter((badge) =>
    badge.nombre.toLowerCase().includes(badgeSearch.toLowerCase()) ||
    badge.descripcion.toLowerCase().includes(badgeSearch.toLowerCase())
  );

  const filteredUsers = users.filter((user) =>
    user.nombre?.toLowerCase().includes(userSearch.toLowerCase()) ||
    user.apellido?.toLowerCase().includes(userSearch.toLowerCase()) ||
    user.email?.toLowerCase().includes(userSearch.toLowerCase()) ||
    user.numero_socio?.toLowerCase().includes(userSearch.toLowerCase())
  );

  const canValidate = selectedBadge && selectedUser;

  return (
    <div className="min-h-screen bg-white" data-testid="admin-badge-validation-page">
      <Navbar />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-bold ">Validar Badges</h1>
            <p className="text-muted-foreground">Otorga badges manualmente a los alumnos</p>
          </div>
          <Button
            className="rounded-full"
            onClick={handleOpenValidate}
            data-testid="validate-badge-btn"
          >
            <Award className="w-4 h-4 mr-2" />
            Validar Badge
          </Button>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
          <Card>
            <CardContent className="p-4 flex items-center gap-4">
              <div className="w-12 h-12 rounded-full bg-black/5 flex items-center justify-center">
                <Award className="w-6 h-6" />
              </div>
              <div>
                <p className="text-2xl font-bold ">{badges.length}</p>
                <p className="text-sm text-muted-foreground">Badges activos</p>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 flex items-center gap-4">
              <div className="w-12 h-12 rounded-full bg-black/5 flex items-center justify-center">
                <User className="w-6 h-6" />
              </div>
              <div>
                <p className="text-2xl font-bold ">{users.length}</p>
                <p className="text-sm text-muted-foreground">Alumnos</p>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 flex items-center gap-4">
              <div className="w-12 h-12 rounded-full bg-black/5 flex items-center justify-center">
                <CheckCircle2 className="w-6 h-6" />
              </div>
              <div>
                <p className="text-2xl font-bold ">
                  {badges.filter(b => b.requisito_tipo === "custom").length}
                </p>
                <p className="text-sm text-muted-foreground">Retos personalizados</p>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Badges list */}
        <Card>
          <CardContent className="p-0">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Badge</TableHead>
                  <TableHead>Descripción</TableHead>
                  <TableHead>Tipo</TableHead>
                  <TableHead>Requisito</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {badges.map((badge) => {
                  const IconComponent = Icons[badge.icono] || Icons.Award;
                  const isCustomIcon = badge.icono_tipo === "custom";
                  return (
                    <TableRow key={badge.badge_id} data-testid={`badge-row-${badge.badge_id}`}>
                      <TableCell>
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 rounded-full bg-black text-white flex items-center justify-center overflow-hidden">
                            {isCustomIcon ? (
                              <img src={badge.icono} alt={badge.nombre} className="w-6 h-6 object-contain" />
                            ) : (
                              <IconComponent className="w-5 h-5" />
                            )}
                          </div>
                          <span className="font-medium">{badge.nombre}</span>
                        </div>
                      </TableCell>
                      <TableCell className="text-muted-foreground max-w-xs truncate">
                        {badge.descripcion}
                      </TableCell>
                      <TableCell>
                        <span className="px-2 py-1 rounded-full bg-muted text-xs">
                          {badge.requisito_tipo === "checkins" ? "Check-ins" :
                           badge.requisito_tipo === "nivel" ? "Nivel" :
                           badge.requisito_tipo === "dias_consecutivos" ? "Días consecutivos" :
                           badge.requisito_tipo === "acciones_acumuladas" ? "Acciones acumuladas" :
                           "Personalizado"}
                        </span>
                      </TableCell>
                      <TableCell>{badge.requisito_valor}</TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          </CardContent>
        </Card>

        {/* Validate Badge Dialog */}
        <Dialog open={showValidateDialog} onOpenChange={setShowValidateDialog}>
          <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Validar Badge</DialogTitle>
              <DialogDescription>
                Selecciona un reto y un alumno para otorgar el badge
              </DialogDescription>
            </DialogHeader>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 my-4">
              {/* Badge Selection */}
              <div className="space-y-4">
                <Label className="text-base font-semibold">1. Seleccionar Reto</Label>
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                  <Input
                    placeholder="Buscar reto..."
                    className="pl-10"
                    value={badgeSearch}
                    onChange={(e) => setBadgeSearch(e.target.value)}
                    data-testid="badge-search-input"
                  />
                </div>
                <div className="border rounded-lg max-h-60 overflow-y-auto">
                  {filteredBadges.length === 0 ? (
                    <p className="p-4 text-center text-muted-foreground">No hay retos</p>
                  ) : (
                    filteredBadges.map((badge) => {
                      const IconComponent = Icons[badge.icono] || Icons.Award;
                      const isCustomIcon = badge.icono_tipo === "custom";
                      const isSelected = selectedBadge?.badge_id === badge.badge_id;
                      return (
                        <button
                          key={badge.badge_id}
                          className={`w-full p-3 flex items-center gap-3 hover:bg-muted/50 transition-colors border-b last:border-b-0 text-left ${
                            isSelected ? "bg-black text-white hover:bg-black" : ""
                          }`}
                          onClick={() => setSelectedBadge(badge)}
                          data-testid={`select-badge-${badge.badge_id}`}
                        >
                          <div className={`w-10 h-10 rounded-full flex items-center justify-center overflow-hidden ${
                            isSelected ? "bg-white text-black" : "bg-black text-white"
                          }`}>
                            {isCustomIcon ? (
                              <img src={badge.icono} alt={badge.nombre} className="w-6 h-6 object-contain" />
                            ) : (
                              <IconComponent className="w-5 h-5" />
                            )}
                          </div>
                          <div>
                            <p className="font-medium">{badge.nombre}</p>
                            <p className={`text-xs ${isSelected ? "text-white/70" : "text-muted-foreground"}`}>
                              {badge.descripcion}
                            </p>
                          </div>
                        </button>
                      );
                    })
                  )}
                </div>
              </div>

              {/* User Selection */}
              <div className="space-y-4">
                <Label className="text-base font-semibold">2. Seleccionar Alumno</Label>
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                  <Input
                    placeholder="Buscar alumno..."
                    className="pl-10"
                    value={userSearch}
                    onChange={(e) => setUserSearch(e.target.value)}
                    data-testid="user-search-input"
                  />
                </div>
                <div className="border rounded-lg max-h-60 overflow-y-auto">
                  {filteredUsers.length === 0 ? (
                    <p className="p-4 text-center text-muted-foreground">No hay alumnos</p>
                  ) : (
                    filteredUsers.map((user) => {
                      const isSelected = selectedUser?.user_id === user.user_id;
                      return (
                        <button
                          key={user.user_id}
                          className={`w-full p-3 flex items-center gap-3 hover:bg-muted/50 transition-colors border-b last:border-b-0 text-left ${
                            isSelected ? "bg-black text-white hover:bg-black" : ""
                          }`}
                          onClick={() => handleSelectUser(user)}
                          data-testid={`select-user-${user.user_id}`}
                        >
                          <div className={`w-10 h-10 rounded-full flex items-center justify-center ${
                            isSelected ? "bg-white text-black" : "bg-muted"
                          }`}>
                            <User className="w-5 h-5" />
                          </div>
                          <div>
                            <p className="font-medium">{user.nombre} {user.apellido}</p>
                            <p className={`text-xs ${isSelected ? "text-white/70" : "text-muted-foreground"}`}>
                              {user.numero_socio} • {user.email}
                            </p>
                          </div>
                        </button>
                      );
                    })
                  )}
                </div>
              </div>
            </div>

            {/* Acciones Acumuladas Input */}
            {selectedBadge?.requisito_tipo === "acciones_acumuladas" && selectedUser && (
              <Card className="bg-blue-50 border-blue-200">
                <CardContent className="p-4">
                  <Label className="text-sm font-semibold mb-3 block flex items-center gap-2">
                    <Plus className="w-4 h-4" />
                    3. Registrar Acciones
                  </Label>
                  
                  {/* Progress bar if user has progress */}
                  {userBadgeProgress[selectedBadge.badge_id] && (
                    <div className="mb-4">
                      <div className="flex justify-between text-sm mb-1">
                        <span>Progreso actual</span>
                        <span className="font-medium">
                          {userBadgeProgress[selectedBadge.badge_id].current_progress} / {selectedBadge.requisito_valor}
                        </span>
                      </div>
                      <Progress 
                        value={(userBadgeProgress[selectedBadge.badge_id].current_progress / selectedBadge.requisito_valor) * 100} 
                        className="h-2"
                      />
                    </div>
                  )}
                  
                  <div className="flex items-center gap-4">
                    <div className="flex-1">
                      <Label className="text-xs text-muted-foreground mb-1 block">Cantidad de acciones a registrar</Label>
                      <Input
                        type="number"
                        min="1"
                        value={accionesAmount}
                        onChange={(e) => setAccionesAmount(Math.max(1, parseInt(e.target.value) || 1))}
                        className="text-lg font-bold text-center"
                        data-testid="acciones-amount-input"
                      />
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

            {/* Selection Summary */}
            {(selectedBadge || selectedUser) && (
              <Card className="bg-muted">
                <CardContent className="p-4">
                  <Label className="text-sm font-semibold mb-2 block">Resumen</Label>
                  <div className="flex items-center gap-2 flex-wrap">
                    {selectedBadge && (
                      <span className="px-3 py-1 bg-black text-white rounded-full text-sm flex items-center gap-2">
                        <Award className="w-4 h-4" />
                        {selectedBadge.nombre}
                      </span>
                    )}
                    {selectedBadge && selectedUser && (
                      <span className="text-muted-foreground">→</span>
                    )}
                    {selectedUser && (
                      <span className="px-3 py-1 bg-black text-white rounded-full text-sm flex items-center gap-2">
                        <User className="w-4 h-4" />
                        {selectedUser.nombre} {selectedUser.apellido}
                      </span>
                    )}
                  </div>
                </CardContent>
              </Card>
            )}

            <DialogFooter>
              <Button variant="outline" onClick={() => setShowValidateDialog(false)}>
                Cancelar
              </Button>
              <Button
                onClick={handleValidateBadge}
                disabled={!canValidate}
                data-testid="confirm-validate-badge-btn"
              >
                <CheckCircle2 className="w-4 h-4 mr-2" />
                Validar Badge
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </main>
    </div>
  );
}
