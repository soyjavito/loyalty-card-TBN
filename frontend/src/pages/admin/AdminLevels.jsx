import { useState, useEffect } from "react";
import Navbar from "../../components/Navbar";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
import { Input } from "../../components/ui/input";
import { Label } from "../../components/ui/label";
import { Textarea } from "../../components/ui/textarea";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "../../components/ui/dialog";
import { toast } from "sonner";
import { Plus, Edit, Trash2, Layers } from "lucide-react";
import ReactQuill from "react-quill-new";
import "react-quill-new/dist/quill.snow.css";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function AdminLevels() {
  const [levels, setLevels] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showDialog, setShowDialog] = useState(false);
  const [editingLevel, setEditingLevel] = useState(null);
  const [formData, setFormData] = useState({
    nombre: "",
    color_bg: "#E6DACE",
    color_bg_secondary: "#D4C5B5",
    color_text: "#5C4D3C",
    color_border: "#C7B299",
    min_checkins: 0,
    orden: 1,
    checkins_requeridos: 4,
    descripcion_tarjeta: "",
    beneficios: "",
  });

  useEffect(() => {
    fetchLevels();
  }, []);

  const fetchLevels = async () => {
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/levels/`, {
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (response.ok) {
        const data = await response.json();
        setLevels(data);
      }
    } catch (error) {
      console.error("Error fetching levels:", error);
      toast.error("Error al cargar niveles");
    } finally {
      setIsLoading(false);
    }
  };

  const handleOpenCreate = () => {
    setEditingLevel(null);
    setFormData({
      nombre: "",
      color_bg: "#E6DACE",
      color_bg_secondary: "#D4C5B5",
      color_text: "#5C4D3C",
      color_border: "#C7B299",
      min_checkins: 0,
      orden: levels.length + 1,
      checkins_requeridos: 4,
      descripcion_tarjeta: "",
      beneficios: "",
    });
    setShowDialog(true);
  };

  // Parse gradient to get colors
  const parseGradient = (bg) => {
    const match = bg?.match(/#[A-Fa-f0-9]{6}/g);
    return match ? { primary: match[0], secondary: match[1] || match[0] } : { primary: "#E6DACE", secondary: "#D4C5B5" };
  };

  const handleOpenEdit = (level) => {
    setEditingLevel(level);
    const colors = parseGradient(level.color_bg);
    setFormData({
      nombre: level.nombre,
      color_bg: colors.primary,
      color_bg_secondary: colors.secondary,
      color_text: level.color_text,
      color_border: level.color_border,
      min_checkins: level.min_checkins,
      orden: level.orden,
      checkins_requeridos: level.checkins_requeridos || 4,
      descripcion_tarjeta: level.descripcion_tarjeta || "",
      beneficios: level.beneficios || "",
    });
    setShowDialog(true);
  };

  const handleSubmit = async () => {
    const token = localStorage.getItem("session_token");
    const url = editingLevel 
      ? `${API}/levels/${editingLevel.level_id}/` 
      : `${API}/levels/`;
    const method = editingLevel ? "PUT" : "POST";

    // Build gradient from colors
    const submitData = {
      nombre: formData.nombre,
      color_bg: `linear-gradient(135deg, ${formData.color_bg} 0%, ${formData.color_bg_secondary} 100%)`,
      color_text: formData.color_text,
      color_border: formData.color_border,
      min_checkins: formData.min_checkins,
      orden: formData.orden,
      checkins_requeridos: formData.checkins_requeridos,
      descripcion_tarjeta: formData.descripcion_tarjeta,
      beneficios: formData.beneficios,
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
        toast.success(editingLevel ? "Nivel actualizado" : "Nivel creado");
        setShowDialog(false);
        fetchLevels();
      } else {
        toast.error("Error al guardar nivel");
      }
    } catch (error) {
      toast.error("Error de conexión");
    }
  };

  const handleDelete = async (levelId) => {
    if (!confirm("¿Estás seguro de eliminar este nivel?")) return;
    const token = localStorage.getItem("session_token");

    try {
      const response = await fetch(`${API}/levels/${levelId}/`, {
        method: "DELETE",
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });

      if (response.ok) {
        toast.success("Nivel eliminado");
        fetchLevels();
      } else {
        toast.error("Error al eliminar nivel");
      }
    } catch (error) {
      toast.error("Error de conexión");
    }
  };

  const presetColors = [
    { name: "Bronce", bg: "linear-gradient(135deg, #E6DACE 0%, #D4C5B5 100%)", text: "#5C4D3C", border: "#C7B299" },
    { name: "Plata", bg: "linear-gradient(135deg, #F5F5F7 0%, #E2E2E5 100%)", text: "#4A4A4F", border: "#D1D1D6" },
    { name: "Oro", bg: "linear-gradient(135deg, #FDFBF7 0%, #F2E8C9 100%)", text: "#85754E", border: "#E6D5A9" },
    { name: "Platino", bg: "linear-gradient(135deg, #E8E8E8 0%, #CACACA 100%)", text: "#333333", border: "#999999" },
    { name: "Diamante", bg: "linear-gradient(135deg, #E0F7FA 0%, #B2EBF2 100%)", text: "#006064", border: "#80DEEA" },
  ];

  return (
    <div className="min-h-screen bg-white" data-testid="admin-levels-page">
      <Navbar />
      
      <main className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-bold ">Niveles de Membresía</h1>
            <p className="text-muted-foreground">Configura los niveles de tarjetas</p>
          </div>
          <Button
            className="rounded-full"
            onClick={handleOpenCreate}
            data-testid="create-level-btn"
          >
            <Plus className="w-4 h-4 mr-2" />
            Nuevo Nivel
          </Button>
        </div>

        {/* Levels grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {levels.map((level) => (
            <Card key={level.level_id} className="overflow-hidden" data-testid={`level-card-${level.level_id}`}>
              <div
                className="h-32 flex items-center justify-center relative"
                style={{
                  background: level.color_bg,
                  borderBottom: `2px solid ${level.color_border}`,
                }}
              >
                <span
                  className="text-3xl font-bold font-garet"
                  style={{ color: level.color_text }}
                >
                  {level.nombre}
                </span>
                <div className="absolute top-2 right-2 flex gap-1">
                  <Button
                    size="icon"
                    variant="ghost"
                    className="w-8 h-8 bg-white/50 hover:bg-white/80"
                    onClick={() => handleOpenEdit(level)}
                  >
                    <Edit className="w-4 h-4" />
                  </Button>
                  <Button
                    size="icon"
                    variant="ghost"
                    className="w-8 h-8 bg-white/50 hover:bg-white/80 text-destructive"
                    onClick={() => handleDelete(level.level_id)}
                  >
                    <Trash2 className="w-4 h-4" />
                  </Button>
                </div>
              </div>
              <CardContent className="p-4">
                <div className="flex justify-between items-center">
                  <div>
                    <p className="text-sm text-muted-foreground">Mín. check-ins</p>
                    <p className="font-bold text-lg">{level.min_checkins}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm text-muted-foreground">Orden</p>
                    <p className="font-bold text-lg">{level.orden}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        {/* Info about level-specific settings */}
        {levels.length > 0 && (
          <div className="p-4 border border-dashed rounded-lg mt-8">
            <h4 className="font-medium mb-2">Configuración por Nivel</h4>
            <p className="text-sm text-muted-foreground mb-3">
              Las siguientes opciones se configuran individualmente para cada nivel de tarjeta:
            </p>
            <ul className="text-sm text-muted-foreground space-y-1 ml-4 list-disc">
              <li><strong>Check-ins requeridos:</strong> Cantidad de visitas para mantener el nivel</li>
              <li><strong>Descripción de tarjeta:</strong> Texto en la parte trasera de la tarjeta</li>
              <li><strong>Beneficios:</strong> Beneficios visibles para alumnos en "Mi TBN Rewards"</li>
              <li><strong>Colores:</strong> Fondo, texto y borde de la tarjeta</li>
            </ul>
          </div>
        )}

        {levels.length === 0 && !isLoading && (
          <Card className="p-12 text-center">
            <Layers className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
            <p className="text-lg font-medium mb-2">No hay niveles configurados</p>
            <p className="text-muted-foreground mb-4">Crea el primer nivel de membresía</p>
            <Button onClick={handleOpenCreate}>
              <Plus className="w-4 h-4 mr-2" />
              Crear Nivel
            </Button>
          </Card>
        )}

        {/* Create/Edit dialog */}
        <Dialog open={showDialog} onOpenChange={setShowDialog}>
          <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>{editingLevel ? "Editar Nivel" : "Nuevo Nivel"}</DialogTitle>
            </DialogHeader>
            <div className="space-y-4">
              <div className="space-y-2">
                <Label>Nombre del Nivel</Label>
                <Input
                  value={formData.nombre}
                  onChange={(e) => setFormData({ ...formData, nombre: e.target.value })}
                  placeholder="Ej: Bronce, Plata, Oro..."
                  data-testid="level-nombre-input"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Mínimo de Check-ins</Label>
                  <Input
                    type="number"
                    value={formData.min_checkins}
                    onChange={(e) => setFormData({ ...formData, min_checkins: parseInt(e.target.value) || 0 })}
                    data-testid="level-min-checkins-input"
                  />
                </div>
                <div className="space-y-2">
                  <Label>Orden</Label>
                  <Input
                    type="number"
                    value={formData.orden}
                    onChange={(e) => setFormData({ ...formData, orden: parseInt(e.target.value) || 1 })}
                    data-testid="level-orden-input"
                  />
                </div>
              </div>

              {/* Color presets */}
              <div className="space-y-2">
                <Label>Colores Predefinidos</Label>
                <div className="flex flex-wrap gap-2">
                  {presetColors.map((preset) => (
                    <button
                      key={preset.name}
                      className="w-12 h-12 rounded-lg border-2 transition-transform hover:scale-110"
                      style={{
                        background: preset.bg,
                        borderColor: preset.border,
                      }}
                      onClick={() => {
                        const colors = preset.bg.match(/#[A-Fa-f0-9]{6}/g);
                        setFormData({
                          ...formData,
                          color_bg: colors?.[0] || "#E6DACE",
                          color_bg_secondary: colors?.[1] || colors?.[0] || "#D4C5B5",
                          color_text: preset.text,
                          color_border: preset.border,
                        });
                      }}
                      title={preset.name}
                    />
                  ))}
                </div>
              </div>

              {/* Custom colors */}
              <div className="space-y-2">
                <Label>Colores Personalizados</Label>
                <div className="grid grid-cols-4 gap-3">
                  <div className="space-y-1">
                    <Label className="text-xs">Fondo 1</Label>
                    <Input
                      type="color"
                      value={formData.color_bg}
                      onChange={(e) => setFormData({ ...formData, color_bg: e.target.value })}
                      className="h-10 p-1 cursor-pointer"
                    />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs">Fondo 2</Label>
                    <Input
                      type="color"
                      value={formData.color_bg_secondary}
                      onChange={(e) => setFormData({ ...formData, color_bg_secondary: e.target.value })}
                      className="h-10 p-1 cursor-pointer"
                    />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs">Texto</Label>
                    <Input
                      type="color"
                      value={formData.color_text}
                      onChange={(e) => setFormData({ ...formData, color_text: e.target.value })}
                      className="h-10 p-1 cursor-pointer"
                    />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-xs">Borde</Label>
                    <Input
                      type="color"
                      value={formData.color_border}
                      onChange={(e) => setFormData({ ...formData, color_border: e.target.value })}
                      className="h-10 p-1 cursor-pointer"
                    />
                  </div>
                </div>
              </div>

              {/* Level-specific settings */}
              <div className="space-y-2 p-4 bg-muted rounded-lg">
                <Label className="font-semibold">Configuración de retención para este nivel</Label>
                <div className="grid grid-cols-1 gap-4 mt-2">
                  <div className="space-y-2">
                    <Label className="text-sm">Check-ins requeridos para mantener nivel</Label>
                    <Input
                      type="number"
                      value={formData.checkins_requeridos}
                      onChange={(e) => setFormData({ ...formData, checkins_requeridos: parseInt(e.target.value) || 1 })}
                      placeholder="4"
                    />
                    <p className="text-xs text-muted-foreground">
                      Visitas mínimas en el período de evaluación para mantener este nivel
                    </p>
                  </div>
                  <div className="space-y-2">
                    <Label className="text-sm">Descripción de la tarjeta</Label>
                    <Textarea
                      value={formData.descripcion_tarjeta}
                      onChange={(e) => setFormData({ ...formData, descripcion_tarjeta: e.target.value })}
                      placeholder="Descripción que aparece en la parte trasera de la tarjeta..."
                      rows={2}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label className="text-sm">Beneficios del nivel</Label>
                    <p className="text-xs text-muted-foreground mb-1">
                      Visible para alumnos en la sección "Mi TBN Rewards"
                    </p>
                    <ReactQuill
                      theme="snow"
                      value={formData.beneficios}
                      onChange={(val) => setFormData({ ...formData, beneficios: val })}
                      placeholder="Describe los beneficios de este nivel..."
                      modules={{
                        toolbar: [
                          [{ header: [1, 2, 3, false] }],
                          ["bold", "italic", "underline"],
                          [{ list: "ordered" }, { list: "bullet" }],
                          ["link"],
                          ["clean"],
                        ],
                      }}
                    />
                  </div>
                </div>
              </div>

              {/* Preview */}
              <div className="space-y-2">
                <Label>Vista Previa</Label>
                <div
                  className="h-24 rounded-xl flex items-center justify-center"
                  style={{
                    background: `linear-gradient(135deg, ${formData.color_bg} 0%, ${formData.color_bg_secondary} 100%)`,
                    border: `2px solid ${formData.color_border}`,
                  }}
                >
                  <span
                    className="text-xl font-bold "
                    style={{ color: formData.color_text }}
                  >
                    {formData.nombre || "Nombre del Nivel"}
                  </span>
                </div>
              </div>
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={() => setShowDialog(false)}>
                Cancelar
              </Button>
              <Button onClick={handleSubmit} data-testid="submit-level-btn">
                {editingLevel ? "Guardar Cambios" : "Crear Nivel"}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </main>
    </div>
  );
}
