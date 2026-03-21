import { useState, useEffect } from "react";
import Navbar from "../../components/Navbar";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
import { Input } from "../../components/ui/input";
import { Label } from "../../components/ui/label";
import { Textarea } from "../../components/ui/textarea";
import { Switch } from "../../components/ui/switch";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "../../components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "../../components/ui/select";
import { toast } from "sonner";
import { Plus, Edit, Trash2, Award } from "lucide-react";
import * as Icons from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const AVAILABLE_ICONS = [
  "Award", "Trophy", "Medal", "Star", "Target", "Flame", "Zap", 
  "Heart", "Crown", "Sparkles", "Rocket", "Mountain", "Footprints",
  "Timer", "Calendar", "CheckCircle", "Flag", "Gift"
];

export default function AdminBadges() {
  const [badges, setBadges] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showDialog, setShowDialog] = useState(false);
  const [editingBadge, setEditingBadge] = useState(null);
  const [formData, setFormData] = useState({
    nombre: "",
    descripcion: "",
    icono: "Award",
    icono_tipo: "lucide",
    requisito_tipo: "checkins",
    requisito_valor: 1,
    activo: true,
  });
  const [customIconUrl, setCustomIconUrl] = useState("");

  useEffect(() => {
    fetchBadges();
  }, []);

  const fetchBadges = async () => {
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/badges/`, {
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (response.ok) {
        const data = await response.json();
        setBadges(data);
      }
    } catch (error) {
      console.error("Error fetching badges:", error);
      toast.error("Error al cargar badges");
    } finally {
      setIsLoading(false);
    }
  };

  const handleOpenCreate = () => {
    setEditingBadge(null);
    setFormData({
      nombre: "",
      descripcion: "",
      icono: "Award",
      icono_tipo: "lucide",
      requisito_tipo: "checkins",
      requisito_valor: 1,
      activo: true,
    });
    setCustomIconUrl("");
    setShowDialog(true);
  };

  const handleOpenEdit = (badge) => {
    setEditingBadge(badge);
    setFormData({
      nombre: badge.nombre,
      descripcion: badge.descripcion,
      icono: badge.icono,
      icono_tipo: badge.icono_tipo || "lucide",
      requisito_tipo: badge.requisito_tipo,
      requisito_valor: badge.requisito_valor,
      activo: badge.activo,
    });
    setCustomIconUrl(badge.icono_tipo === "custom" ? badge.icono : "");
    setShowDialog(true);
  };

  const handleSubmit = async () => {
    const token = localStorage.getItem("session_token");
    const url = editingBadge 
      ? `${API}/badges/${editingBadge.badge_id}/` 
      : `${API}/badges/`;
    const method = editingBadge ? "PUT" : "POST";

    // Use custom URL if icono_tipo is custom
    const submitData = {
      ...formData,
      icono: formData.icono_tipo === "custom" ? customIconUrl : formData.icono,
    };

    try {
      const response = await fetch(url, {
        method,
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        credentials: "include",
        body: JSON.stringify(submitData),
      });

      if (response.ok) {
        toast.success(editingBadge ? "Badge actualizado" : "Badge creado");
        setShowDialog(false);
        fetchBadges();
      } else {
        toast.error("Error al guardar badge");
      }
    } catch (error) {
      toast.error("Error de conexión");
    }
  };

  const handleDelete = async (badgeId) => {
    if (!confirm("¿Estás seguro de eliminar este badge?")) return;
    const token = localStorage.getItem("session_token");

    try {
      const response = await fetch(`${API}/badges/${badgeId}/`, {
        method: "DELETE",
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });

      if (response.ok) {
        toast.success("Badge eliminado");
        fetchBadges();
      } else {
        toast.error("Error al eliminar badge");
      }
    } catch (error) {
      toast.error("Error de conexión");
    }
  };

  const getRequirementLabel = (tipo) => {
    switch (tipo) {
      case "checkins": return "Check-ins";
      case "nivel": return "Nivel";
      case "dias_consecutivos": return "Días consecutivos";
      case "acciones_acumuladas": return "Acciones acumuladas";
      case "custom": return "Personalizado";
      default: return tipo;
    }
  };

  return (
    <div className="min-h-screen bg-white" data-testid="admin-badges-page">
      <Navbar />
      
      <main className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-bold ">Gestión de Badges</h1>
            <p className="text-muted-foreground">Configura los logros y retos</p>
          </div>
          <Button
            className="rounded-full"
            onClick={handleOpenCreate}
            data-testid="create-badge-btn"
          >
            <Plus className="w-4 h-4 mr-2" />
            Nuevo Badge
          </Button>
        </div>

        {/* Badges grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {badges.map((badge) => {
            const IconComponent = Icons[badge.icono] || Icons.Award;
            const isCustomIcon = badge.icono_tipo === "custom";
            return (
              <Card key={badge.badge_id} className={`overflow-hidden ${!badge.activo ? "opacity-50" : ""}`} data-testid={`badge-admin-card-${badge.badge_id}`}>
                <CardContent className="p-6">
                  <div className="flex items-start justify-between mb-4">
                    <div className="w-16 h-16 rounded-full bg-black text-white flex items-center justify-center overflow-hidden">
                      {isCustomIcon ? (
                        <img src={badge.icono} alt={badge.nombre} className="w-10 h-10 object-contain" />
                      ) : (
                        <IconComponent className="w-8 h-8" strokeWidth={1.5} />
                      )}
                    </div>
                    <div className="flex gap-1">
                      <Button
                        size="icon"
                        variant="ghost"
                        className="w-8 h-8"
                        onClick={() => handleOpenEdit(badge)}
                      >
                        <Edit className="w-4 h-4" />
                      </Button>
                      <Button
                        size="icon"
                        variant="ghost"
                        className="w-8 h-8 text-destructive"
                        onClick={() => handleDelete(badge.badge_id)}
                      >
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  </div>
                  <h3 className="font-bold text-lg mb-1">{badge.nombre}</h3>
                  <p className="text-sm text-muted-foreground mb-4">{badge.descripcion}</p>
                  <div className="flex items-center justify-between text-sm">
                    <span className="bg-muted px-2 py-1 rounded">
                      {getRequirementLabel(badge.requisito_tipo)}: {badge.requisito_valor}
                    </span>
                    <span className={`px-2 py-1 rounded ${badge.activo ? "bg-green-100 text-green-800" : "bg-red-100 text-red-800"}`}>
                      {badge.activo ? "Activo" : "Inactivo"}
                    </span>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>

        {badges.length === 0 && !isLoading && (
          <Card className="p-12 text-center">
            <Award className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
            <p className="text-lg font-medium mb-2">No hay badges configurados</p>
            <p className="text-muted-foreground mb-4">Crea el primer badge de logros</p>
            <Button onClick={handleOpenCreate}>
              <Plus className="w-4 h-4 mr-2" />
              Crear Badge
            </Button>
          </Card>
        )}

        {/* Create/Edit dialog */}
        <Dialog open={showDialog} onOpenChange={setShowDialog}>
          <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>{editingBadge ? "Editar Badge" : "Nuevo Badge"}</DialogTitle>
            </DialogHeader>
            <div className="space-y-4">
              <div className="space-y-2">
                <Label>Nombre</Label>
                <Input
                  value={formData.nombre}
                  onChange={(e) => setFormData({ ...formData, nombre: e.target.value })}
                  placeholder="Ej: Primer Paso, Campeón..."
                  data-testid="badge-nombre-input"
                />
              </div>

              <div className="space-y-2">
                <Label>Descripción</Label>
                <Textarea
                  value={formData.descripcion}
                  onChange={(e) => setFormData({ ...formData, descripcion: e.target.value })}
                  placeholder="Describe cómo obtener este badge..."
                  data-testid="badge-descripcion-input"
                />
              </div>

              <div className="space-y-2">
                <Label>Tipo de Ícono</Label>
                <Select
                  value={formData.icono_tipo}
                  onValueChange={(value) => setFormData({ ...formData, icono_tipo: value })}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="lucide">Íconos predefinidos</SelectItem>
                    <SelectItem value="custom">Ícono personalizado (URL)</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {formData.icono_tipo === "lucide" ? (
                <div className="space-y-2">
                  <Label>Ícono</Label>
                  <div className="grid grid-cols-6 gap-2">
                    {AVAILABLE_ICONS.map((iconName) => {
                      const IconComponent = Icons[iconName];
                      return (
                        <button
                          key={iconName}
                          className={`p-3 rounded-lg border-2 transition-all ${
                            formData.icono === iconName 
                              ? "border-black bg-black text-white" 
                              : "border-muted hover:border-black"
                          }`}
                          onClick={() => setFormData({ ...formData, icono: iconName })}
                        >
                          <IconComponent className="w-5 h-5 mx-auto" />
                        </button>
                      );
                    })}
                  </div>
                </div>
              ) : (
                <div className="space-y-2">
                  <Label>URL del Ícono</Label>
                  <Input
                    value={customIconUrl}
                    onChange={(e) => setCustomIconUrl(e.target.value)}
                    placeholder="https://ejemplo.com/mi-icono.png"
                    data-testid="badge-custom-icon-url"
                  />
                  <p className="text-xs text-muted-foreground">
                    Sube tu imagen a un servicio como Imgur o Cloudinary y pega la URL aquí.
                    Formatos recomendados: PNG, SVG. Tamaño: 64x64px o mayor.
                  </p>
                  {customIconUrl && (
                    <div className="flex items-center gap-4 p-3 bg-muted rounded-lg">
                      <img 
                        src={customIconUrl} 
                        alt="Preview" 
                        className="w-12 h-12 object-contain"
                        onError={(e) => e.target.style.display = 'none'}
                      />
                      <span className="text-sm text-muted-foreground">Vista previa</span>
                    </div>
                  )}
                </div>
              )}

              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Tipo de Requisito</Label>
                  <Select
                    value={formData.requisito_tipo}
                    onValueChange={(value) => setFormData({ ...formData, requisito_tipo: value })}
                  >
                    <SelectTrigger data-testid="badge-requisito-tipo-select">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="checkins">Check-ins</SelectItem>
                      <SelectItem value="nivel">Nivel</SelectItem>
                      <SelectItem value="dias_consecutivos">Días consecutivos</SelectItem>
                      <SelectItem value="acciones_acumuladas">Acciones acumuladas</SelectItem>
                      <SelectItem value="custom">Personalizado</SelectItem>
                    </SelectContent>
                  </Select>
                  {formData.requisito_tipo === "acciones_acumuladas" && (
                    <p className="text-xs text-muted-foreground">
                      Las acciones se registrarán manualmente desde "Validar Badges"
                    </p>
                  )}
                </div>
                <div className="space-y-2">
                  <Label>Valor Requisito</Label>
                  <Input
                    type="number"
                    value={formData.requisito_valor}
                    onChange={(e) => setFormData({ ...formData, requisito_valor: parseInt(e.target.value) || 1 })}
                    data-testid="badge-requisito-valor-input"
                  />
                </div>
              </div>

              <div className="flex items-center justify-between">
                <Label>Badge Activo</Label>
                <Switch
                  checked={formData.activo}
                  onCheckedChange={(checked) => setFormData({ ...formData, activo: checked })}
                  data-testid="badge-activo-switch"
                />
              </div>

              {/* Preview */}
              <div className="space-y-2">
                <Label>Vista Previa</Label>
                <div className="flex items-center gap-4 p-4 bg-muted rounded-lg">
                  <div className="w-16 h-16 rounded-full bg-black text-white flex items-center justify-center overflow-hidden">
                    {formData.icono_tipo === "custom" && customIconUrl ? (
                      <img src={customIconUrl} alt="Preview" className="w-10 h-10 object-contain" />
                    ) : (
                      (() => {
                        const IconComponent = Icons[formData.icono] || Icons.Award;
                        return <IconComponent className="w-8 h-8" />;
                      })()
                    )}
                  </div>
                  <div>
                    <p className="font-bold">{formData.nombre || "Nombre del Badge"}</p>
                    <p className="text-sm text-muted-foreground">
                      {formData.descripcion || "Descripción del badge"}
                    </p>
                  </div>
                </div>
              </div>
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={() => setShowDialog(false)}>
                Cancelar
              </Button>
              <Button onClick={handleSubmit} data-testid="submit-badge-btn">
                {editingBadge ? "Guardar Cambios" : "Crear Badge"}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </main>
    </div>
  );
}
