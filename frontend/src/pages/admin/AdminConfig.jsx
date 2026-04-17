import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../../components/Navbar";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
import { Input } from "../../components/ui/input";
import { Label } from "../../components/ui/label";
import { toast } from "sonner";
import { Save, Settings, Layers, Award, Clock, Users, Shield, FileText } from "lucide-react";
import ReactQuill from "react-quill-new";
import "react-quill-new/dist/quill.snow.css";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function AdminConfig() {
  const navigate = useNavigate();
  const [config, setConfig] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [formData, setFormData] = useState({
    retention_period_days: 30,
    terminos_condiciones: "",
  });

  useEffect(() => {
    fetchConfig();
  }, []);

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
        setFormData({
          retention_period_days: data.retention_period_days || 30,
          terminos_condiciones: data.terminos_condiciones || "",
        });
      }
    } catch (error) {
      console.error("Error fetching config:", error);
      toast.error("Error al cargar configuración");
    } finally {
      setIsLoading(false);
    }
  };

  const handleSave = async () => {
    setIsSaving(true);
    const token = localStorage.getItem("session_token");

    try {
      const response = await fetch(`${API}/config/`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        credentials: "include",
        body: JSON.stringify(formData),
      });

      if (response.ok) {
        toast.success("Configuración guardada");
        fetchConfig();
      } else {
        toast.error("Error al guardar configuración");
      }
    } catch (error) {
      toast.error("Error de conexión");
    } finally {
      setIsSaving(false);
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-white">
        <Navbar />
        <main className="max-w-4xl mx-auto px-4 py-8">
          <div className="animate-pulse space-y-6">
            <div className="h-32 bg-muted rounded-xl" />
            <div className="h-64 bg-muted rounded-xl" />
          </div>
        </main>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-white" data-testid="admin-config-page">
      <Navbar />
      
      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold ">Configuración</h1>
          <p className="text-muted-foreground">Ajustes generales de la aplicación</p>
        </div>

        {/* Quick links */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-8">
          <Card 
            className="cursor-pointer hover-lift" 
            onClick={() => navigate("/admin/niveles")}
            data-testid="goto-levels-btn"
          >
            <CardContent className="p-4 flex items-center gap-4">
              <div className="w-12 h-12 rounded-full bg-black/5 flex items-center justify-center">
                <Layers className="w-6 h-6" />
              </div>
              <div>
                <p className="font-medium">Niveles</p>
                <p className="text-sm text-muted-foreground">Colores, check-ins, descripciones</p>
              </div>
            </CardContent>
          </Card>
          <Card 
            className="cursor-pointer hover-lift" 
            onClick={() => navigate("/admin/badges")}
            data-testid="goto-badges-btn"
          >
            <CardContent className="p-4 flex items-center gap-4">
              <div className="w-12 h-12 rounded-full bg-black/5 flex items-center justify-center">
                <Award className="w-6 h-6" />
              </div>
              <div>
                <p className="font-medium">Badges</p>
                <p className="text-sm text-muted-foreground">Gestionar retos y logros</p>
              </div>
            </CardContent>
          </Card>
          <Card 
            className="cursor-pointer hover-lift" 
            onClick={() => navigate("/admin/staff")}
            data-testid="goto-staff-btn"
          >
            <CardContent className="p-4 flex items-center gap-4">
              <div className="w-12 h-12 rounded-full bg-black/5 flex items-center justify-center">
                <Shield className="w-6 h-6" />
              </div>
              <div>
                <p className="font-medium">Staff</p>
                <p className="text-sm text-muted-foreground">Gestionar miembros del equipo</p>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Main config */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Settings className="w-5 h-5" />
              Configuración General
            </CardTitle>
            <CardDescription>
              Ajustes que aplican a todo el sistema
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* Retention settings */}
            <div className="p-4 bg-muted rounded-lg space-y-4">
              <div className="flex items-center gap-2 mb-2">
                <Clock className="w-4 h-4" />
                <h3 className="font-semibold">Período de Evaluación</h3>
              </div>
              <p className="text-sm text-muted-foreground mb-4">
                Define cada cuántos días se evalúa si un alumno mantiene su nivel actual. 
                La cantidad de check-ins requeridos se configura en cada nivel individualmente.
              </p>
              <div className="max-w-xs">
                <div className="space-y-2">
                  <Label>Período de Evaluación (días)</Label>
                  <Input
                    type="number"
                    value={formData.retention_period_days}
                    onChange={(e) => setFormData({ ...formData, retention_period_days: parseInt(e.target.value) || 30 })}
                    data-testid="config-retention-days-input"
                  />
                  <p className="text-xs text-muted-foreground">
                    Cada cuántos días se verifica la actividad del alumno
                  </p>
                </div>
              </div>
            </div>

            {/* Info about level-specific settings */}
            <div className="p-4 border border-dashed rounded-lg">
              <h4 className="font-medium mb-2">Configuracion por Nivel</h4>
              <p className="text-sm text-muted-foreground mb-3">
                Las siguientes opciones se configuran individualmente para cada nivel de tarjeta:
              </p>
              <ul className="text-sm text-muted-foreground space-y-1 ml-4 list-disc">
                <li><strong>Check-ins requeridos:</strong> Cantidad de visitas para mantener el nivel</li>
                <li><strong>Descripcion de tarjeta:</strong> Texto en la parte trasera de la tarjeta</li>
                <li><strong>Beneficios:</strong> Beneficios visibles para alumnos en "Mi Membresia"</li>
                <li><strong>Colores:</strong> Fondo, texto y borde de la tarjeta</li>
              </ul>
              <Button 
                variant="outline" 
                size="sm" 
                className="mt-4"
                onClick={() => navigate("/admin/niveles")}
              >
                <Layers className="w-4 h-4 mr-2" />
                Ir a Configuracion de Niveles
              </Button>
            </div>

            {/* Terms and conditions */}
            <div className="p-4 bg-muted rounded-lg space-y-4">
              <div className="flex items-center gap-2 mb-2">
                <FileText className="w-4 h-4" />
                <h3 className="font-semibold">Terminos y Condiciones</h3>
              </div>
              <p className="text-sm text-muted-foreground mb-4">
                Contenido visible para los alumnos en la seccion "Terminos y Condiciones". Puedes usar formato enriquecido.
              </p>
              <ReactQuill
                theme="snow"
                value={formData.terminos_condiciones}
                onChange={(val) => setFormData({ ...formData, terminos_condiciones: val })}
                placeholder="Escribe los terminos y condiciones del programa de fidelizacion..."
                modules={{
                  toolbar: [
                    [{ header: [1, 2, 3, false] }],
                    ["bold", "italic", "underline"],
                    [{ list: "ordered" }, { list: "bullet" }],
                    ["link"],
                    ["clean"],
                  ],
                }}
                data-testid="config-terminos-editor"
              />
            </div>

            <div className="flex justify-end">
              <Button
                onClick={handleSave}
                disabled={isSaving}
                className="rounded-full"
                data-testid="save-config-btn"
              >
                {isSaving ? "Guardando..." : "Guardar Configuración"}
                <Save className="w-4 h-4 ml-2" />
              </Button>
            </div>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
