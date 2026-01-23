import { useState, useEffect } from "react";
import Navbar from "../../components/Navbar";
import { Card, CardContent } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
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
  DialogDescription,
  DialogFooter,
} from "../../components/ui/dialog";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "../../components/ui/alert-dialog";
import { toast } from "sonner";
import { TrendingDown, AlertTriangle, Users, Calendar, CheckCircle2, RefreshCw } from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function AdminDegradation() {
  const [preview, setPreview] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [showConfirmDialog, setShowConfirmDialog] = useState(false);
  const [degradationResult, setDegradationResult] = useState(null);
  const [isProcessing, setIsProcessing] = useState(false);

  useEffect(() => {
    fetchPreview();
  }, []);

  const fetchPreview = async () => {
    setIsLoading(true);
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/config/degradation-preview`, {
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (response.ok) {
        const data = await response.json();
        setPreview(data);
      } else {
        toast.error("Error al cargar vista previa");
      }
    } catch (error) {
      toast.error("Error de conexión");
    } finally {
      setIsLoading(false);
    }
  };

  const handleApplyDegradation = async () => {
    setIsProcessing(true);
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/config/check-degradation`, {
        method: "POST",
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (response.ok) {
        const data = await response.json();
        setDegradationResult(data);
        setShowConfirmDialog(false);
        toast.success(data.message);
        fetchPreview(); // Refresh preview
      } else {
        const error = await response.json();
        toast.error(error.detail || "Error al aplicar degradación");
      }
    } catch (error) {
      toast.error("Error de conexión");
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div className="min-h-screen bg-white" data-testid="admin-degradation-page">
      <Navbar />

      <main className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-bold font-['Syne']">Degradación de Niveles</h1>
            <p className="text-muted-foreground">
              Verifica y aplica la degradación automática de niveles
            </p>
          </div>
          <div className="flex gap-2">
            <Button
              variant="outline"
              className="rounded-full"
              onClick={fetchPreview}
              disabled={isLoading}
            >
              <RefreshCw className={`w-4 h-4 mr-2 ${isLoading ? "animate-spin" : ""}`} />
              Actualizar
            </Button>
            <Button
              className="rounded-full"
              onClick={() => setShowConfirmDialog(true)}
              disabled={!preview || preview.total_at_risk === 0}
              data-testid="apply-degradation-btn"
            >
              <TrendingDown className="w-4 h-4 mr-2" />
              Aplicar Degradación
            </Button>
          </div>
        </div>

        {/* Stats Cards */}
        {preview && (
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 mb-8">
            <Card>
              <CardContent className="p-4 flex items-center gap-4">
                <div className="w-12 h-12 rounded-full bg-black/5 flex items-center justify-center">
                  <Users className="w-6 h-6" />
                </div>
                <div>
                  <p className="text-2xl font-bold font-['Syne']">{preview.total_alumnos}</p>
                  <p className="text-sm text-muted-foreground">Total Alumnos</p>
                </div>
              </CardContent>
            </Card>
            <Card className={preview.total_at_risk > 0 ? "border-orange-300 bg-orange-50" : ""}>
              <CardContent className="p-4 flex items-center gap-4">
                <div className={`w-12 h-12 rounded-full flex items-center justify-center ${
                  preview.total_at_risk > 0 ? "bg-orange-200" : "bg-black/5"
                }`}>
                  <AlertTriangle className={`w-6 h-6 ${preview.total_at_risk > 0 ? "text-orange-600" : ""}`} />
                </div>
                <div>
                  <p className="text-2xl font-bold font-['Syne']">{preview.total_at_risk}</p>
                  <p className="text-sm text-muted-foreground">En Riesgo</p>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4 flex items-center gap-4">
                <div className="w-12 h-12 rounded-full bg-black/5 flex items-center justify-center">
                  <Calendar className="w-6 h-6" />
                </div>
                <div>
                  <p className="text-2xl font-bold font-['Syne']">{preview.retention_period_days}</p>
                  <p className="text-sm text-muted-foreground">Días del Período</p>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4 flex items-center gap-4">
                <div className="w-12 h-12 rounded-full bg-black/5 flex items-center justify-center">
                  <CheckCircle2 className="w-6 h-6" />
                </div>
                <div>
                  <p className="text-2xl font-bold font-['Syne']">
                    {preview.total_alumnos - preview.total_at_risk}
                  </p>
                  <p className="text-sm text-muted-foreground">Al Día</p>
                </div>
              </CardContent>
            </Card>
          </div>
        )}

        {/* At Risk Users Table */}
        <Card>
          <CardContent className="p-0">
            <div className="p-4 border-b">
              <h2 className="font-semibold flex items-center gap-2">
                <AlertTriangle className="w-5 h-5 text-orange-500" />
                Alumnos en Riesgo de Degradación
              </h2>
              <p className="text-sm text-muted-foreground mt-1">
                Estos alumnos no han cumplido con los check-ins requeridos en el período
              </p>
            </div>
            
            {isLoading ? (
              <div className="p-8 text-center text-muted-foreground">Cargando...</div>
            ) : preview?.at_risk_users.length === 0 ? (
              <div className="p-8 text-center">
                <CheckCircle2 className="w-12 h-12 text-green-500 mx-auto mb-4" />
                <p className="text-lg font-medium">¡Todos los alumnos están al día!</p>
                <p className="text-muted-foreground">
                  No hay alumnos pendientes de degradación
                </p>
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Alumno</TableHead>
                    <TableHead>Nivel Actual</TableHead>
                    <TableHead>Check-ins</TableHead>
                    <TableHead>Requeridos</TableHead>
                    <TableHead>Déficit</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {preview?.at_risk_users.map((user) => (
                    <TableRow key={user.user_id} data-testid={`at-risk-${user.user_id}`}>
                      <TableCell>
                        <div>
                          <p className="font-medium">{user.nombre}</p>
                          <p className="text-sm text-muted-foreground">{user.email}</p>
                        </div>
                      </TableCell>
                      <TableCell>
                        <span className="px-2 py-1 rounded-full bg-muted text-sm">
                          {user.current_level}
                        </span>
                      </TableCell>
                      <TableCell className="text-center">{user.checkins_in_period}</TableCell>
                      <TableCell className="text-center">{user.checkins_required}</TableCell>
                      <TableCell>
                        <span className="px-2 py-1 rounded-full bg-red-100 text-red-700 text-sm font-medium">
                          -{user.deficit}
                        </span>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>

        {/* Confirm Dialog */}
        <AlertDialog open={showConfirmDialog} onOpenChange={setShowConfirmDialog}>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>¿Aplicar degradación de niveles?</AlertDialogTitle>
              <AlertDialogDescription>
                Esta acción degradará a <strong>{preview?.total_at_risk} alumnos</strong> que no
                han cumplido con los check-ins requeridos en los últimos{" "}
                <strong>{preview?.retention_period_days} días</strong>.
                <br /><br />
                Se les enviará una notificación automática informándoles del cambio.
              </AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel disabled={isProcessing}>Cancelar</AlertDialogCancel>
              <AlertDialogAction
                onClick={handleApplyDegradation}
                disabled={isProcessing}
                className="bg-red-600 hover:bg-red-700"
              >
                {isProcessing ? "Procesando..." : "Sí, aplicar degradación"}
              </AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>

        {/* Result Dialog */}
        <Dialog open={!!degradationResult} onOpenChange={() => setDegradationResult(null)}>
          <DialogContent className="max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle className="flex items-center gap-2">
                <CheckCircle2 className="w-6 h-6 text-green-600" />
                Degradación Completada
              </DialogTitle>
              <DialogDescription>
                {degradationResult?.message}
              </DialogDescription>
            </DialogHeader>
            
            {degradationResult?.degraded_users.length > 0 && (
              <div className="space-y-2 mt-4">
                <p className="font-medium">Usuarios degradados:</p>
                <div className="max-h-60 overflow-y-auto space-y-2">
                  {degradationResult.degraded_users.map((user) => (
                    <div key={user.user_id} className="p-3 bg-muted/30 rounded-lg">
                      <p className="font-medium">{user.nombre}</p>
                      <p className="text-sm text-muted-foreground">
                        Nivel {user.from_level} → Nivel {user.to_level}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}
            
            <DialogFooter>
              <Button onClick={() => setDegradationResult(null)} className="rounded-full">
                Cerrar
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </main>
    </div>
  );
}
