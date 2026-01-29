import { useState, useEffect } from "react";
import Navbar from "../../components/Navbar";
import CheckinSuccessOverlay from "../../components/CheckinSuccessOverlay";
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
import { toast } from "sonner";
import { Search, Plus, CheckCircle2, Clock, User, QrCode, UserCheck } from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function AdminCheckins() {
  const [checkins, setCheckins] = useState([]);
  const [users, setUsers] = useState([]);
  const [filteredCheckins, setFilteredCheckins] = useState([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [showSuccessOverlay, setShowSuccessOverlay] = useState(false);
  const [successData, setSuccessData] = useState(null);
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [selectedUserId, setSelectedUserId] = useState("");
  const [userSearchQuery, setUserSearchQuery] = useState("");
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [selectedUserId, setSelectedUserId] = useState("");

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    if (searchQuery) {
      const filtered = checkins.filter((c) => {
        const user = users.find((u) => u.user_id === c.user_id);
        return (
          user?.nombre?.toLowerCase().includes(searchQuery.toLowerCase()) ||
          user?.apellido?.toLowerCase().includes(searchQuery.toLowerCase()) ||
          user?.numero_socio?.toLowerCase().includes(searchQuery.toLowerCase())
        );
      });
      setFilteredCheckins(filtered);
    } else {
      setFilteredCheckins(checkins);
    }
  }, [searchQuery, checkins, users]);

  const fetchData = async () => {
    const token = localStorage.getItem("session_token");
    const headers = token ? { Authorization: `Bearer ${token}` } : {};

    try {
      // Fetch only alumnos (not staff) - note trailing slash
      const usersResponse = await fetch(`${API}/users/?tipo=alumnos`, {
        credentials: "include",
        headers,
      });
      if (usersResponse.ok) {
        const usersData = await usersResponse.json();
        setUsers(usersData);
      }

      // Fetch all checkins (admin view)
      const checkinsResponse = await fetch(`${API}/checkins/`, {
        credentials: "include",
        headers,
      });
      if (checkinsResponse.ok) {
        const checkinsData = await checkinsResponse.json();
        setCheckins(checkinsData);
        setFilteredCheckins(checkinsData);
      }
    } catch (error) {
      console.error("Error fetching data:", error);
      toast.error("Error al cargar datos");
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateCheckin = async () => {
    if (!selectedUserId) {
      toast.error("Selecciona un usuario");
      return;
    }

    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/checkins/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        credentials: "include",
        body: JSON.stringify({ user_id: selectedUserId }),
      });

      if (response.ok) {
        const user = users.find((u) => u.user_id === selectedUserId);
        // Show success overlay
        setSuccessData({
          userName: `${user?.nombre} ${user?.apellido}`,
          userLevel: user?.nivel_nombre || `Nivel ${user?.nivel_actual}`,
          totalCheckins: (user?.total_checkins || 0) + 1
        });
        setShowSuccessOverlay(true);
        setShowCreateDialog(false);
        setSelectedUserId("");
        fetchData();
      } else {
        const data = await response.json();
        toast.error(data.detail || "Error al registrar check-in");
      }
    } catch (error) {
      toast.error("Error de conexión");
    }
  };

  const getUserInfo = (userId) => {
    return users.find((u) => u.user_id === userId);
  };

  const todayCheckins = checkins.filter((c) => {
    const today = new Date().toDateString();
    return new Date(c.created_at).toDateString() === today;
  });

  // users already filtered to alumnos from API
  const alumnos = users;

  const handleCloseSuccessOverlay = () => {
    setShowSuccessOverlay(false);
    setSuccessData(null);
  };

  return (
    <div className="min-h-screen bg-white" data-testid="admin-checkins-page">
      <Navbar />

      {/* Success Overlay */}
      <CheckinSuccessOverlay
        isVisible={showSuccessOverlay}
        userName={successData?.userName}
        userLevel={successData?.userLevel}
        totalCheckins={successData?.totalCheckins}
        onClose={handleCloseSuccessOverlay}
      />
      
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-bold font-['Syne']">Check-ins</h1>
            <p className="text-muted-foreground">{todayCheckins.length} check-ins hoy</p>
          </div>
          <Button
            className="rounded-full"
            onClick={() => setShowCreateDialog(true)}
            data-testid="new-checkin-btn"
          >
            <Plus className="w-4 h-4 mr-2" />
            Nuevo Check-in
          </Button>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
          <Card>
            <CardContent className="p-4 flex items-center gap-4">
              <div className="w-12 h-12 rounded-full bg-black/5 flex items-center justify-center">
                <CheckCircle2 className="w-6 h-6" />
              </div>
              <div>
                <p className="text-2xl font-bold font-['Syne']">{todayCheckins.length}</p>
                <p className="text-sm text-muted-foreground">Check-ins hoy</p>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 flex items-center gap-4">
              <div className="w-12 h-12 rounded-full bg-black/5 flex items-center justify-center">
                <Clock className="w-6 h-6" />
              </div>
              <div>
                <p className="text-2xl font-bold font-['Syne']">{checkins.length}</p>
                <p className="text-sm text-muted-foreground">Total check-ins</p>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 flex items-center gap-4">
              <div className="w-12 h-12 rounded-full bg-black/5 flex items-center justify-center">
                <User className="w-6 h-6" />
              </div>
              <div>
                <p className="text-2xl font-bold font-['Syne']">{alumnos.length}</p>
                <p className="text-sm text-muted-foreground">Alumnos activos</p>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Search */}
        <Card className="mb-6">
          <CardContent className="p-4">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
              <Input
                placeholder="Buscar por nombre o número de socio..."
                className="pl-10"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                data-testid="search-checkins-input"
              />
            </div>
          </CardContent>
        </Card>

        {/* Checkins table */}
        <Card>
          <CardContent className="p-0">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Usuario</TableHead>
                  <TableHead>No. Socio</TableHead>
                  <TableHead>Fecha</TableHead>
                  <TableHead>Hora</TableHead>
                  <TableHead>Estado</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredCheckins.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={5} className="text-center py-8 text-muted-foreground">
                      No hay check-ins registrados
                    </TableCell>
                  </TableRow>
                ) : (
                  filteredCheckins.map((checkin) => {
                    const user = getUserInfo(checkin.user_id);
                    return (
                      <TableRow key={checkin.checkin_id} data-testid={`checkin-row-${checkin.checkin_id}`}>
                        <TableCell>
                          <p className="font-medium">
                            {user?.nombre} {user?.apellido}
                          </p>
                        </TableCell>
                        <TableCell className="font-mono text-sm">
                          {user?.numero_socio}
                        </TableCell>
                        <TableCell>
                          {new Date(checkin.created_at).toLocaleDateString("es-MX", {
                            day: "numeric",
                            month: "short",
                            year: "numeric",
                          })}
                        </TableCell>
                        <TableCell>
                          {new Date(checkin.created_at).toLocaleTimeString("es-MX", {
                            hour: "2-digit",
                            minute: "2-digit",
                          })}
                        </TableCell>
                        <TableCell>
                          <span className={`inline-flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-full ${
                            checkin.method === "qr"
                              ? "bg-purple-100 text-purple-800" 
                              : "bg-green-100 text-green-800"
                          }`}>
                            {checkin.method === "qr" ? (
                              <>
                                <QrCode className="w-3 h-3" />
                                Validado QR
                              </>
                            ) : (
                              <>
                                <UserCheck className="w-3 h-3" />
                                Validado Manual
                              </>
                            )}
                          </span>
                        </TableCell>
                      </TableRow>
                    );
                  })
                )}
              </TableBody>
            </Table>
          </CardContent>
        </Card>

        {/* Create checkin dialog */}
        <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
          <DialogContent className="max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Registrar Check-in</DialogTitle>
              <DialogDescription>
                Selecciona el alumno para registrar su visita
              </DialogDescription>
            </DialogHeader>
            <div className="space-y-4">
              <div className="space-y-2">
                <Label>Alumno</Label>
                <Select value={selectedUserId} onValueChange={setSelectedUserId}>
                  <SelectTrigger data-testid="select-user-checkin">
                    <SelectValue placeholder="Seleccionar alumno..." />
                  </SelectTrigger>
                  <SelectContent>
                    {alumnos.map((user) => (
                      <SelectItem key={user.user_id} value={user.user_id}>
                        {user.nombre} {user.apellido} - {user.numero_socio}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              {selectedUserId && (
                <Card className="bg-muted">
                  <CardContent className="p-4">
                    {(() => {
                      const user = users.find((u) => u.user_id === selectedUserId);
                      return (
                        <div className="space-y-2">
                          <p className="font-medium">{user?.nombre} {user?.apellido}</p>
                          <div className="flex gap-4 text-sm text-muted-foreground">
                            <span>Nivel: {user?.nivel_actual}</span>
                            <span>Visitas: {user?.total_checkins}</span>
                          </div>
                        </div>
                      );
                    })()}
                  </CardContent>
                </Card>
              )}
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={() => setShowCreateDialog(false)}>
                Cancelar
              </Button>
              <Button onClick={handleCreateCheckin} data-testid="submit-checkin-btn">
                <CheckCircle2 className="w-4 h-4 mr-2" />
                Registrar Check-in
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </main>
    </div>
  );
}
