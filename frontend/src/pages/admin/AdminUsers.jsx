import { useState, useEffect } from "react";
import Navbar from "../../components/Navbar";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
import { Input } from "../../components/ui/input";
import { Label } from "../../components/ui/label";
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "../../components/ui/select";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "../../components/ui/dropdown-menu";
import { toast } from "sonner";
import { Search, MoreHorizontal, UserPlus, Trash2, Edit, Eye, EyeOff, Award, Calendar, Info, CheckCircle2 } from "lucide-react";
import * as Icons from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function AdminUsers() {
  const [users, setUsers] = useState([]);
  const [filteredUsers, setFilteredUsers] = useState([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [editingUser, setEditingUser] = useState(null);
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [showDetailsDialog, setShowDetailsDialog] = useState(false);
  const [selectedUserDetails, setSelectedUserDetails] = useState(null);
  const [userCheckins, setUserCheckins] = useState([]);
  const [userBadges, setUserBadges] = useState([]);
  const [allBadges, setAllBadges] = useState([]);
  const [config, setConfig] = useState(null);
  const [newUser, setNewUser] = useState({
    nombre: "",
    apellido: "",
    email: "",
    telefono: "",
    password: "",
  });

  useEffect(() => {
    fetchUsers();
    fetchConfig();
    fetchAllBadges();
  }, []);

  useEffect(() => {
    if (searchQuery) {
      const filtered = users.filter(
        (u) =>
          u.nombre?.toLowerCase().includes(searchQuery.toLowerCase()) ||
          u.apellido?.toLowerCase().includes(searchQuery.toLowerCase()) ||
          u.email?.toLowerCase().includes(searchQuery.toLowerCase()) ||
          u.numero_socio?.toLowerCase().includes(searchQuery.toLowerCase())
      );
      setFilteredUsers(filtered);
    } else {
      setFilteredUsers(users);
    }
  }, [searchQuery, users]);

  const fetchConfig = async () => {
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/config/`, {
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (response.ok) {
        const data = await response.json();
        setConfig(data);
      }
    } catch (error) {
      console.error("Error fetching config:", error);
    }
  };

  const fetchAllBadges = async () => {
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/badges/`, {
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (response.ok) {
        const data = await response.json();
        setAllBadges(data);
      }
    } catch (error) {
      console.error("Error fetching badges:", error);
    }
  };

  const fetchUsers = async () => {
    const token = localStorage.getItem("session_token");
    try {
      // Only fetch alumnos (not staff) - note the trailing slash
      const response = await fetch(`${API}/users/?tipo=alumnos`, {
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (response.ok) {
        const data = await response.json();
        setUsers(data);
        setFilteredUsers(data);
      }
    } catch (error) {
      console.error("Error fetching users:", error);
      toast.error("Error al cargar usuarios");
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateUser = async () => {
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/auth/register/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        credentials: "include",
        body: JSON.stringify(newUser),
      });

      if (response.ok) {
        toast.success("Alumno creado");
        setShowCreateDialog(false);
        setShowPassword(false);
        setNewUser({ nombre: "", apellido: "", email: "", telefono: "", password: "" });
        fetchUsers();
      } else {
        const data = await response.json();
        toast.error(data.detail || "Error al crear usuario");
      }
    } catch (error) {
      toast.error("Error de conexión");
    }
  };

  const handleUpdateUser = async () => {
    if (!editingUser) return;
    const token = localStorage.getItem("session_token");
    
    try {
      const response = await fetch(`${API}/users/${editingUser.user_id}`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        credentials: "include",
        body: JSON.stringify({
          nombre: editingUser.nombre,
          apellido: editingUser.apellido,
          telefono: editingUser.telefono,
          role: editingUser.role,
        }),
      });

      if (response.ok) {
        toast.success("Usuario actualizado");
        setEditingUser(null);
        fetchUsers();
      } else {
        toast.error("Error al actualizar usuario");
      }
    } catch (error) {
      toast.error("Error de conexión");
    }
  };

  const handleDeleteUser = async (userId) => {
    if (!confirm("¿Estás seguro de eliminar este usuario?")) return;
    const token = localStorage.getItem("session_token");
    
    try {
      const response = await fetch(`${API}/users/${userId}`, {
        method: "DELETE",
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });

      if (response.ok) {
        toast.success("Usuario eliminado");
        fetchUsers();
      } else {
        toast.error("Error al eliminar usuario");
      }
    } catch (error) {
      toast.error("Error de conexión");
    }
  };

  const getRoleBadgeStyle = (role) => {
    switch (role) {
      case "admin":
        return "bg-black text-white";
      case "gerencia":
        return "bg-purple-100 text-purple-800";
      case "recepcion":
        return "bg-blue-100 text-blue-800";
      default:
        return "bg-muted text-muted-foreground";
    }
  };

  const handleViewDetails = async (user) => {
    setSelectedUserDetails(user);
    setShowDetailsDialog(true);
    
    const token = localStorage.getItem("session_token");
    const headers = token ? { Authorization: `Bearer ${token}` } : {};
    
    try {
      // Fetch user's checkins
      const checkinsResponse = await fetch(`${API}/checkins/?user_id=${user.user_id}`, {
        credentials: "include",
        headers,
      });
      if (checkinsResponse.ok) {
        const data = await checkinsResponse.json();
        // Filter checkins for this user only
        const userCheckins = data.filter(c => c.user_id === user.user_id);
        setUserCheckins(userCheckins.slice(0, 20)); // Last 20
      }
      
      // Fetch user's badges
      const badgesResponse = await fetch(`${API}/badges/user/${user.user_id}`, {
        credentials: "include",
        headers,
      });
      if (badgesResponse.ok) {
        const data = await badgesResponse.json();
        setUserBadges(data);
      }
    } catch (error) {
      console.error("Error fetching user details:", error);
    }
  };

  const formatDate = (dateString) => {
    if (!dateString) return "-";
    try {
      return new Date(dateString).toLocaleDateString("es-MX", {
        day: "2-digit",
        month: "short",
        year: "numeric"
      });
    } catch {
      return "-";
    }
  };

  const formatDateTime = (dateString) => {
    if (!dateString) return "-";
    try {
      return new Date(dateString).toLocaleString("es-MX", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit"
      });
    } catch {
      return "-";
    }
  };

  const getNextCutDate = (user) => {
    if (!user.periodo_inicio || !config) return "-";
    try {
      const periodoInicio = new Date(user.periodo_inicio);
      const retentionDays = config.retention_period_days || 30;
      const nextCut = new Date(periodoInicio);
      nextCut.setDate(nextCut.getDate() + retentionDays);
      return formatDate(nextCut.toISOString());
    } catch {
      return "-";
    }
  };

  return (
    <div className="min-h-screen bg-white" data-testid="admin-users-page">
      <Navbar />
      
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-bold ">Alumnos</h1>
            <p className="text-muted-foreground">{users.length} alumnos registrados</p>
          </div>
          <Button
            className="rounded-full"
            onClick={() => setShowCreateDialog(true)}
            data-testid="create-user-btn"
          >
            <UserPlus className="w-4 h-4 mr-2" />
            Nuevo Alumno
          </Button>
        </div>

        {/* Search */}
        <Card className="mb-6">
          <CardContent className="p-4">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
              <Input
                placeholder="Buscar por nombre, email o número de socio..."
                className="pl-10"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                data-testid="search-users-input"
              />
            </div>
          </CardContent>
        </Card>

        {/* Users table */}
        <Card>
          <CardContent className="p-0 overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Alumno</TableHead>
                  <TableHead>No. Socio</TableHead>
                  <TableHead>Fecha Alta</TableHead>
                  <TableHead>Próximo Corte</TableHead>
                  <TableHead>Nivel</TableHead>
                  <TableHead>Visitas</TableHead>
                  <TableHead>Badges</TableHead>
                  <TableHead className="text-right">Acciones</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredUsers.map((user) => (
                  <TableRow key={user.user_id} data-testid={`user-row-${user.user_id}`}>
                    <TableCell>
                      <button 
                        className="text-left hover:underline"
                        onClick={() => handleViewDetails(user)}
                      >
                        <p className="font-medium">{user.nombre} {user.apellido}</p>
                        <p className="text-sm text-muted-foreground">{user.email}</p>
                      </button>
                    </TableCell>
                    <TableCell className="font-mono text-sm">{user.numero_socio}</TableCell>
                    <TableCell className="text-sm">{formatDate(user.created_at)}</TableCell>
                    <TableCell className="text-sm">{getNextCutDate(user)}</TableCell>
                    <TableCell>
                      <span className="px-2 py-1 rounded-full bg-muted text-sm">
                        {user.nivel_nombre || `Nivel ${user.nivel_actual}`}
                      </span>
                    </TableCell>
                    <TableCell>{user.total_checkins}</TableCell>
                    <TableCell>
                      <div className="flex items-center gap-1">
                        <Award className="w-4 h-4 text-muted-foreground" />
                        <span>{user.badges_count || 0}</span>
                      </div>
                    </TableCell>
                    <TableCell className="text-right">
                      <DropdownMenu>
                        <DropdownMenuTrigger asChild>
                          <Button variant="ghost" size="icon" data-testid={`user-actions-${user.user_id}`}>
                            <MoreHorizontal className="w-4 h-4" />
                          </Button>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end">
                          <DropdownMenuItem onClick={() => handleViewDetails(user)}>
                            <Info className="w-4 h-4 mr-2" />
                            Detalles
                          </DropdownMenuItem>
                          <DropdownMenuItem onClick={() => setEditingUser(user)}>
                            <Edit className="w-4 h-4 mr-2" />
                            Editar
                          </DropdownMenuItem>
                          <DropdownMenuItem
                            className="text-destructive"
                            onClick={() => handleDeleteUser(user.user_id)}
                          >
                            <Trash2 className="w-4 h-4 mr-2" />
                            Eliminar
                          </DropdownMenuItem>
                        </DropdownMenuContent>
                      </DropdownMenu>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>

        {/* Create user dialog */}
        <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
          <DialogContent className="max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Nuevo Alumno</DialogTitle>
            </DialogHeader>
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Nombre</Label>
                  <Input
                    value={newUser.nombre}
                    onChange={(e) => setNewUser({ ...newUser, nombre: e.target.value })}
                    data-testid="new-user-nombre"
                  />
                </div>
                <div className="space-y-2">
                  <Label>Apellido</Label>
                  <Input
                    value={newUser.apellido}
                    onChange={(e) => setNewUser({ ...newUser, apellido: e.target.value })}
                    data-testid="new-user-apellido"
                  />
                </div>
              </div>
              <div className="space-y-2">
                <Label>Email</Label>
                <Input
                  type="email"
                  value={newUser.email}
                  onChange={(e) => setNewUser({ ...newUser, email: e.target.value })}
                  data-testid="new-user-email"
                />
              </div>
              <div className="space-y-2">
                <Label>Teléfono</Label>
                <Input
                  value={newUser.telefono}
                  onChange={(e) => setNewUser({ ...newUser, telefono: e.target.value })}
                  data-testid="new-user-telefono"
                />
              </div>
              <div className="space-y-2">
                <Label>Contraseña</Label>
                <div className="relative">
                  <Input
                    type={showPassword ? "text" : "password"}
                    value={newUser.password}
                    onChange={(e) => setNewUser({ ...newUser, password: e.target.value })}
                    data-testid="new-user-password"
                    className="pr-10"
                  />
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon"
                    className="absolute right-0 top-0 h-full px-3 hover:bg-transparent"
                    onClick={() => setShowPassword(!showPassword)}
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </Button>
                </div>
              </div>
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={() => { setShowCreateDialog(false); setShowPassword(false); }}>
                Cancelar
              </Button>
              <Button onClick={handleCreateUser} data-testid="submit-new-user">
                Crear Alumno
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* Edit user dialog */}
        <Dialog open={!!editingUser} onOpenChange={() => setEditingUser(null)}>
          <DialogContent className="max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Editar Alumno</DialogTitle>
            </DialogHeader>
            {editingUser && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label>Nombre</Label>
                    <Input
                      value={editingUser.nombre}
                      onChange={(e) => setEditingUser({ ...editingUser, nombre: e.target.value })}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label>Apellido</Label>
                    <Input
                      value={editingUser.apellido}
                      onChange={(e) => setEditingUser({ ...editingUser, apellido: e.target.value })}
                    />
                  </div>
                </div>
                <div className="space-y-2">
                  <Label>Teléfono</Label>
                  <Input
                    value={editingUser.telefono}
                    onChange={(e) => setEditingUser({ ...editingUser, telefono: e.target.value })}
                  />
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label>No. Socio</Label>
                    <Input value={editingUser.numero_socio} disabled />
                  </div>
                  <div className="space-y-2">
                    <Label>Email</Label>
                    <Input value={editingUser.email} disabled />
                  </div>
                </div>
              </div>
            )}
            <DialogFooter>
              <Button variant="outline" onClick={() => setEditingUser(null)}>
                Cancelar
              </Button>
              <Button onClick={handleUpdateUser}>
                Guardar Cambios
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* User Details Dialog */}
        <Dialog open={showDetailsDialog} onOpenChange={setShowDetailsDialog}>
          <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Detalles del Alumno</DialogTitle>
              <DialogDescription>
                Información completa del alumno
              </DialogDescription>
            </DialogHeader>
            
            {selectedUserDetails && (
              <div className="space-y-6">
                {/* User Info */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div>
                    <p className="text-xs text-muted-foreground uppercase">Nombre</p>
                    <p className="font-medium">{selectedUserDetails.nombre} {selectedUserDetails.apellido}</p>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground uppercase">No. Socio</p>
                    <p className="font-mono">{selectedUserDetails.numero_socio}</p>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground uppercase">Email</p>
                    <p className="text-sm">{selectedUserDetails.email}</p>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground uppercase">Teléfono</p>
                    <p className="text-sm">{selectedUserDetails.telefono || "-"}</p>
                  </div>
                </div>

                {/* Stats */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <Card>
                    <CardContent className="p-4 text-center">
                      <p className="text-2xl font-bold">{selectedUserDetails.nivel_nombre || `Nivel ${selectedUserDetails.nivel_actual}`}</p>
                      <p className="text-xs text-muted-foreground">Nivel Actual</p>
                    </CardContent>
                  </Card>
                  <Card>
                    <CardContent className="p-4 text-center">
                      <p className="text-2xl font-bold">{selectedUserDetails.total_checkins || 0}</p>
                      <p className="text-xs text-muted-foreground">Visitas Totales</p>
                    </CardContent>
                  </Card>
                  <Card>
                    <CardContent className="p-4 text-center">
                      <p className="text-2xl font-bold">{selectedUserDetails.checkins_periodo || 0}</p>
                      <p className="text-xs text-muted-foreground">Visitas Período</p>
                    </CardContent>
                  </Card>
                  <Card>
                    <CardContent className="p-4 text-center">
                      <p className="text-2xl font-bold">{userBadges.length || 0}</p>
                      <p className="text-xs text-muted-foreground">Badges</p>
                    </CardContent>
                  </Card>
                </div>

                {/* Dates */}
                <div className="grid grid-cols-2 gap-4">
                  <div className="p-4 bg-muted rounded-lg">
                    <div className="flex items-center gap-2 mb-1">
                      <Calendar className="w-4 h-4" />
                      <p className="text-sm font-medium">Fecha de Alta</p>
                    </div>
                    <p className="text-lg">{formatDate(selectedUserDetails.created_at)}</p>
                  </div>
                  <div className="p-4 bg-muted rounded-lg">
                    <div className="flex items-center gap-2 mb-1">
                      <Calendar className="w-4 h-4" />
                      <p className="text-sm font-medium">Próximo Corte</p>
                    </div>
                    <p className="text-lg">{getNextCutDate(selectedUserDetails)}</p>
                  </div>
                </div>

                {/* Badges */}
                <div>
                  <h3 className="font-semibold mb-3 flex items-center gap-2">
                    <Award className="w-5 h-5" />
                    Badges Obtenidos ({userBadges.length})
                  </h3>
                  {userBadges.length === 0 ? (
                    <p className="text-muted-foreground text-sm">Sin badges obtenidos aún</p>
                  ) : (
                    <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                      {userBadges.map((ub) => {
                        const badge = allBadges.find(b => b.badge_id === ub.badge_id) || {};
                        const IconComponent = Icons[badge.icono] || Icons.Award;
                        const isCustomIcon = badge.icono_tipo === "custom";
                        return (
                          <div key={ub.badge_id} className="p-3 bg-yellow-50 border border-yellow-200 rounded-lg flex items-center gap-3">
                            <div className="w-10 h-10 rounded-full bg-yellow-400 text-white flex items-center justify-center overflow-hidden">
                              {isCustomIcon ? (
                                <img src={badge.icono} alt={badge.nombre} className="w-6 h-6 object-contain" />
                              ) : (
                                <IconComponent className="w-5 h-5" />
                              )}
                            </div>
                            <div>
                              <p className="font-medium text-sm">{badge.nombre || "Badge"}</p>
                              <p className="text-xs text-muted-foreground">{formatDate(ub.earned_at)}</p>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>

                {/* Check-ins History */}
                <div>
                  <h3 className="font-semibold mb-3 flex items-center gap-2">
                    <CheckCircle2 className="w-5 h-5" />
                    Historial de Check-ins (Últimos 20)
                  </h3>
                  {userCheckins.length === 0 ? (
                    <p className="text-muted-foreground text-sm">Sin check-ins registrados</p>
                  ) : (
                    <div className="border rounded-lg max-h-60 overflow-y-auto">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead>Fecha</TableHead>
                            <TableHead>Método</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {userCheckins.map((checkin) => (
                            <TableRow key={checkin.checkin_id}>
                              <TableCell>{formatDateTime(checkin.created_at)}</TableCell>
                              <TableCell>
                                <span className={`px-2 py-1 rounded-full text-xs ${
                                  checkin.method === "qr" ? "bg-blue-100 text-blue-800" : "bg-green-100 text-green-800"
                                }`}>
                                  {checkin.method === "qr" ? "QR" : "Manual"}
                                </span>
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </div>
                  )}
                </div>
              </div>
            )}

            <DialogFooter>
              <Button onClick={() => setShowDetailsDialog(false)}>
                Cerrar
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </main>
    </div>
  );
}
