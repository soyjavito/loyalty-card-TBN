import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../../components/Navbar";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
import { Input } from "../../components/ui/input";
import { Label } from "../../components/ui/label";
import { Textarea } from "../../components/ui/textarea";
import { toast } from "sonner";
import { Save, Settings, Layers, Award, Clock, FileText } from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function AdminConfig() {
  const navigate = useNavigate();
  const [config, setConfig] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [formData, setFormData] = useState({
    retention_period_days: 30,
    checkins_required_retention: 4,
    card_description: "",
  });

  useEffect(() => {
    fetchConfig();
  }, []);

  const fetchConfig = async () => {
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/config`, {
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (response.ok) {
        const data = await response.json();
        setConfig(data);
        setFormData({
          retention_period_days: data.retention_period_days || 30,
          checkins_required_retention: data.checkins_required_retention || 4,
          card_description: data.card_description || "",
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
      const response = await fetch(`${API}/config`, {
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
          <h1 className="text-3xl font-bold font-['Syne']">Configuración</h1>
          <p className="text-muted-foreground">Ajustes generales de la aplicación</p>
        </div>

        {/* Quick links */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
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
                <p className="text-sm text-muted-foreground">Configurar niveles</p>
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
                <p className="text-sm text-muted-foreground">Gestionar logros</p>
              </div>
            </CardContent>
          </Card>
          <Card 
            className="cursor-pointer hover-lift" 
            onClick={() => navigate("/admin/usuarios")}
            data-testid="goto-users-btn"
          >
            <CardContent className="p-4 flex items-center gap-4">
              <div className="w-12 h-12 rounded-full bg-black/5 flex items-center justify-center">
                <Settings className="w-6 h-6" />
              </div>
              <div>
                <p className="font-medium">Usuarios</p>
                <p className="text-sm text-muted-foreground">Gestionar usuarios</p>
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
              Ajusta los parámetros de retención de nivel y descripción de tarjeta
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* Retention settings */}
            <div className="p-4 bg-muted rounded-lg space-y-4">
              <div className="flex items-center gap-2 mb-2">
                <Clock className="w-4 h-4" />
                <h3 className="font-semibold">Retención de Nivel</h3>
              </div>
              <p className="text-sm text-muted-foreground mb-4">
                Configura cuántos check-ins debe realizar un alumno en un período determinado para mantener su nivel actual.
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Período de Evaluación (días)</Label>
                  <Input
                    type="number"
                    value={formData.retention_period_days}
                    onChange={(e) => setFormData({ ...formData, retention_period_days: parseInt(e.target.value) || 30 })}
                    data-testid="config-retention-days-input"
                  />
                  <p className="text-xs text-muted-foreground">
                    Cada cuántos días se evalúa si el alumno mantiene su nivel
                  </p>
                </div>
                <div className="space-y-2">
                  <Label>Check-ins Requeridos</Label>
                  <Input
                    type="number"
                    value={formData.checkins_required_retention}
                    onChange={(e) => setFormData({ ...formData, checkins_required_retention: parseInt(e.target.value) || 4 })}
                    data-testid="config-checkins-required-input"
                  />
                  <p className="text-xs text-muted-foreground">
                    Mínimo de visitas para mantener el nivel
                  </p>
                </div>
              </div>
            </div>

            {/* Card description */}
            <div className="p-4 bg-muted rounded-lg space-y-4">
              <div className="flex items-center gap-2 mb-2">
                <FileText className="w-4 h-4" />
                <h3 className="font-semibold">Descripción de Tarjeta</h3>
              </div>
              <p className="text-sm text-muted-foreground mb-4">
                Este texto aparece en la parte trasera de la tarjeta de fidelización de cada alumno.
              </p>
              <div className="space-y-2">
                <Textarea
                  value={formData.card_description}
                  onChange={(e) => setFormData({ ...formData, card_description: e.target.value })}
                  placeholder="Ej: Tu tarjeta de fidelización del estudio. Acumula visitas y sube de nivel para obtener beneficios exclusivos."
                  rows={3}
                  data-testid="config-card-description-input"
                />
              </div>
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
