import { useState, useEffect } from "react";
import Navbar from "../../components/Navbar";
import { Card, CardContent } from "../../components/ui/card";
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
import { Plus, Edit, Trash2, Award, Settings2, X } from "lucide-react";
import * as Icons from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const AVAILABLE_ICONS = [
  "Award", "Trophy", "Medal", "Star", "Target", "Flame", "Zap",
  "Heart", "Crown", "Sparkles", "Rocket", "Mountain", "Footprints",
  "Timer", "Calendar", "CheckCircle", "Flag", "Gift"
];

const DIFICULTAD_MAP = {
  "1": { label: "Facil", color: "bg-green-100 text-green-800" },
  "2": { label: "Medio", color: "bg-yellow-100 text-yellow-800" },
  "3": { label: "Dificil", color: "bg-orange-100 text-orange-800" },
  "4": { label: "Extremo", color: "bg-red-100 text-red-800" },
};

const REQUISITO_LABELS = {
  checkins: "Check-ins (auto)",
  racha: "Racha (consecutivo)",
  individual: "Individual (manual)",
  progresivo: "Progresivo (manual)",
  acumulativo: "Acumulativo (manual)",
};

export default function AdminBadges() {
  const [badges, setBadges] = useState([]);
  const [categories, setCategories] = useState([]);
  const [families, setFamilies] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showDialog, setShowDialog] = useState(false);
  const [showCatFamDialog, setShowCatFamDialog] = useState(false);
  const [editingBadge, setEditingBadge] = useState(null);
  const [newCatName, setNewCatName] = useState("");
  const [newFamName, setNewFamName] = useState("");

  const defaultForm = {
    nombre: "", descripcion: "", condicion: "",
    icono: "Award", icono_tipo: "lucide",
    requisito_tipo: "checkins", requisito_valor: 1,
    dificultad: "1", categoria_id: "", familia_id: "",
    orden_familia: 0, activo: true,
  };
  const [formData, setFormData] = useState(defaultForm);
  const [customIconUrl, setCustomIconUrl] = useState("");

  useEffect(() => { fetchAll(); }, []);

  const token = () => localStorage.getItem("session_token");
  const authHeaders = () => {
    const t = token();
    return t ? { Authorization: `Bearer ${t}` } : {};
  };

  const fetchAll = async () => {
    try {
      const [bRes, cRes, fRes] = await Promise.all([
        fetch(`${API}/badges/`, { credentials: "include", headers: authHeaders() }),
        fetch(`${API}/badges/categories`, { credentials: "include", headers: authHeaders() }),
        fetch(`${API}/badges/families`, { credentials: "include", headers: authHeaders() }),
      ]);
      if (bRes.ok) setBadges(await bRes.json());
      if (cRes.ok) setCategories(await cRes.json());
      if (fRes.ok) setFamilies(await fRes.json());
    } catch (e) {
      toast.error("Error al cargar datos");
    } finally {
      setIsLoading(false);
    }
  };

  const handleOpenCreate = () => {
    setEditingBadge(null);
    setFormData(defaultForm);
    setCustomIconUrl("");
    setShowDialog(true);
  };

  const handleOpenEdit = (badge) => {
    setEditingBadge(badge);
    setFormData({
      nombre: badge.nombre,
      descripcion: badge.descripcion,
      condicion: badge.condicion || "",
      icono: badge.icono,
      icono_tipo: badge.icono_tipo || "lucide",
      requisito_tipo: badge.requisito_tipo,
      requisito_valor: badge.requisito_valor,
      dificultad: String(badge.dificultad || "1"),
      categoria_id: badge.categoria_id || "",
      familia_id: badge.familia_id || "",
      orden_familia: badge.orden_familia || 0,
      activo: badge.activo,
    });
    setCustomIconUrl(badge.icono_tipo === "custom" ? badge.icono : "");
    setShowDialog(true);
  };

  const handleSubmit = async () => {
    const url = editingBadge
      ? `${API}/badges/${editingBadge.badge_id}/`
      : `${API}/badges/`;
    const method = editingBadge ? "PUT" : "POST";
    const submitData = {
      ...formData,
      dificultad: formData.dificultad,
      icono: formData.icono_tipo === "custom" ? customIconUrl : formData.icono,
      categoria_id: formData.categoria_id || null,
      familia_id: formData.familia_id || null,
    };
    try {
      const response = await fetch(url, {
        method, headers: { "Content-Type": "application/json", ...authHeaders() },
        credentials: "include", body: JSON.stringify(submitData),
      });
      if (response.ok) {
        toast.success(editingBadge ? "Badge actualizado" : "Badge creado");
        setShowDialog(false);
        fetchAll();
      } else {
        const err = await response.json().catch(() => ({}));
        toast.error(err.detail || "Error al guardar badge");
      }
    } catch { toast.error("Error de conexión"); }
  };

  const handleDelete = async (badgeId) => {
    if (!confirm("Eliminar este badge?")) return;
    try {
      const res = await fetch(`${API}/badges/${badgeId}/`, {
        method: "DELETE", credentials: "include", headers: authHeaders(),
      });
      if (res.ok) { toast.success("Badge eliminado"); fetchAll(); }
      else toast.error("Error al eliminar badge");
    } catch { toast.error("Error de conexión"); }
  };

  // --- Category/Family CRUD ---
  const createCategory = async () => {
    if (!newCatName.trim()) return;
    try {
      const res = await fetch(`${API}/badges/categories`, {
        method: "POST", headers: { "Content-Type": "application/json", ...authHeaders() },
        credentials: "include", body: JSON.stringify({ nombre: newCatName.trim() }),
      });
      if (res.ok) { setNewCatName(""); fetchAll(); toast.success("Categoria creada"); }
      else { const d = await res.json().catch(() => ({})); toast.error(d.detail || "Error"); }
    } catch { toast.error("Error de conexión"); }
  };

  const deleteCategory = async (id) => {
    try {
      await fetch(`${API}/badges/categories/${id}`, {
        method: "DELETE", credentials: "include", headers: authHeaders(),
      });
      fetchAll();
    } catch {}
  };

  const createFamily = async () => {
    if (!newFamName.trim()) return;
    try {
      const res = await fetch(`${API}/badges/families`, {
        method: "POST", headers: { "Content-Type": "application/json", ...authHeaders() },
        credentials: "include", body: JSON.stringify({ nombre: newFamName.trim() }),
      });
      if (res.ok) { setNewFamName(""); fetchAll(); toast.success("Familia creada"); }
      else { const d = await res.json().catch(() => ({})); toast.error(d.detail || "Error"); }
    } catch { toast.error("Error de conexión"); }
  };

  const deleteFamily = async (id) => {
    try {
      await fetch(`${API}/badges/families/${id}`, {
        method: "DELETE", credentials: "include", headers: authHeaders(),
      });
      fetchAll();
    } catch {}
  };

  const showNumericField = !["individual", "progresivo"].includes(formData.requisito_tipo);

  return (
    <div className="min-h-screen bg-white" data-testid="admin-badges-page">
      <Navbar />

      <main className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-bold">Gestión de Badges</h1>
            <p className="text-muted-foreground">Configura los logros y retos</p>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" className="rounded-full" onClick={() => setShowCatFamDialog(true)} data-testid="manage-catfam-btn">
              <Settings2 className="w-4 h-4 mr-2" />
              Categorias / Familias
            </Button>
            <Button className="rounded-full" onClick={handleOpenCreate} data-testid="create-badge-btn">
              <Plus className="w-4 h-4 mr-2" />
              Nuevo Badge
            </Button>
          </div>
        </div>

        {/* Badges grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {badges.map((badge) => {
            const IconComponent = Icons[badge.icono] || Icons.Award;
            const isCustomIcon = badge.icono_tipo === "custom";
            const dif = DIFICULTAD_MAP[String(badge.dificultad)] || DIFICULTAD_MAP["1"];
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
                      <Button size="icon" variant="ghost" className="w-8 h-8" onClick={() => handleOpenEdit(badge)}>
                        <Edit className="w-4 h-4" />
                      </Button>
                      <Button size="icon" variant="ghost" className="w-8 h-8 text-destructive" onClick={() => handleDelete(badge.badge_id)}>
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  </div>
                  <h3 className="font-bold text-lg mb-1">{badge.nombre}</h3>
                  <p className="text-sm text-muted-foreground mb-3 line-clamp-2">{badge.descripcion}</p>
                  <div className="flex flex-wrap gap-2 text-xs">
                    <span className={`px-2 py-1 rounded-full font-medium ${dif.color}`}>{dif.label}</span>
                    <span className="bg-muted px-2 py-1 rounded-full">{REQUISITO_LABELS[badge.requisito_tipo] || badge.requisito_tipo}{badge.requisito_valor ? `: ${badge.requisito_valor}` : ""}</span>
                    {badge.categoria_nombre && <span className="bg-blue-50 text-blue-700 px-2 py-1 rounded-full">{badge.categoria_nombre}</span>}
                    {badge.familia_nombre && <span className="bg-purple-50 text-purple-700 px-2 py-1 rounded-full">{badge.familia_nombre}</span>}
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
            <Button onClick={handleOpenCreate}><Plus className="w-4 h-4 mr-2" />Crear Badge</Button>
          </Card>
        )}

        {/* Create/Edit Badge Dialog */}
        <Dialog open={showDialog} onOpenChange={setShowDialog}>
          <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>{editingBadge ? "Editar Badge" : "Nuevo Badge"}</DialogTitle>
            </DialogHeader>
            <div className="space-y-4">
              <div className="space-y-2">
                <Label>Nombre</Label>
                <Input value={formData.nombre} onChange={(e) => setFormData({ ...formData, nombre: e.target.value })} placeholder="Ej: Primer Paso" data-testid="badge-nombre-input" />
              </div>
              <div className="space-y-2">
                <Label>Descripción</Label>
                <Textarea value={formData.descripcion} onChange={(e) => setFormData({ ...formData, descripcion: e.target.value })} placeholder="Cómo obtener este badge..." data-testid="badge-descripcion-input" />
              </div>
              <div className="space-y-2">
                <Label>Condicion</Label>
                <Textarea value={formData.condicion} onChange={(e) => setFormData({ ...formData, condicion: e.target.value })} placeholder="Condicion adicional (opcional)" rows={2} />
              </div>

              {/* Dificultad */}
              <div className="space-y-2">
                <Label>Dificultad</Label>
                <Select value={formData.dificultad} onValueChange={(v) => setFormData({ ...formData, dificultad: v })}>
                  <SelectTrigger data-testid="badge-dificultad-select"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="1">Facil</SelectItem>
                    <SelectItem value="2">Medio</SelectItem>
                    <SelectItem value="3">Dificil</SelectItem>
                    <SelectItem value="4">Extremo</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {/* Categoria + Familia */}
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Categoria</Label>
                  <Select value={formData.categoria_id || "_none"} onValueChange={(v) => setFormData({ ...formData, categoria_id: v === "_none" ? "" : v })}>
                    <SelectTrigger data-testid="badge-categoria-select"><SelectValue placeholder="Sin categoria" /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="_none">Sin categoria</SelectItem>
                      {categories.map((c) => <SelectItem key={c.category_id} value={c.category_id}>{c.nombre}</SelectItem>)}
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-2">
                  <Label>Familia</Label>
                  <Select value={formData.familia_id || "_none"} onValueChange={(v) => setFormData({ ...formData, familia_id: v === "_none" ? "" : v })}>
                    <SelectTrigger data-testid="badge-familia-select"><SelectValue placeholder="Sin familia" /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="_none">Sin familia</SelectItem>
                      {families.map((f) => <SelectItem key={f.family_id} value={f.family_id}>{f.nombre}</SelectItem>)}
                    </SelectContent>
                  </Select>
                </div>
              </div>

              {/* Icon type */}
              <div className="space-y-2">
                <Label>Tipo de Icono</Label>
                <Select value={formData.icono_tipo} onValueChange={(v) => setFormData({ ...formData, icono_tipo: v })}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="lucide">Iconos predefinidos</SelectItem>
                    <SelectItem value="custom">Icono personalizado (URL)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              {formData.icono_tipo === "lucide" ? (
                <div className="space-y-2">
                  <Label>Icono</Label>
                  <div className="grid grid-cols-6 gap-2">
                    {AVAILABLE_ICONS.map((iconName) => {
                      const IC = Icons[iconName];
                      return (
                        <button key={iconName} className={`p-3 rounded-lg border-2 transition-all ${formData.icono === iconName ? "border-black bg-black text-white" : "border-muted hover:border-black"}`} onClick={() => setFormData({ ...formData, icono: iconName })}>
                          <IC className="w-5 h-5 mx-auto" />
                        </button>
                      );
                    })}
                  </div>
                </div>
              ) : (
                <div className="space-y-2">
                  <Label>URL del Icono</Label>
                  <Input value={customIconUrl} onChange={(e) => setCustomIconUrl(e.target.value)} placeholder="https://ejemplo.com/icono.png" data-testid="badge-custom-icon-url" />
                  {customIconUrl && (
                    <div className="flex items-center gap-4 p-3 bg-muted rounded-lg">
                      <img src={customIconUrl} alt="Preview" className="w-12 h-12 object-contain" onError={(e) => e.target.style.display = 'none'} />
                      <span className="text-sm text-muted-foreground">Vista previa</span>
                    </div>
                  )}
                </div>
              )}

              {/* Tipo de requisito + valor */}
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Tipo de Requisito</Label>
                  <Select value={formData.requisito_tipo} onValueChange={(v) => setFormData({ ...formData, requisito_tipo: v })}>
                    <SelectTrigger data-testid="badge-requisito-tipo-select"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="checkins">Check-ins (auto)</SelectItem>
                      <SelectItem value="racha">Racha consecutiva (auto)</SelectItem>
                      <SelectItem value="individual">Individual (manual)</SelectItem>
                      <SelectItem value="progresivo">Progresivo (manual)</SelectItem>
                      <SelectItem value="acumulativo">Acumulativo (manual)</SelectItem>
                    </SelectContent>
                  </Select>
                  <p className="text-xs text-muted-foreground">
                    {formData.requisito_tipo === "checkins" && "Se otorga automaticamente al alcanzar X check-ins totales."}
                    {formData.requisito_tipo === "racha" && "Se otorga al tener X dias consecutivos. Si falta un dia, se reinicia."}
                    {formData.requisito_tipo === "individual" && "Se valida manualmente de forma directa (1 validación = badge)."}
                    {formData.requisito_tipo === "progresivo" && "Requiere X validaciones manuales (cada una suma 1 paso)."}
                    {formData.requisito_tipo === "acumulativo" && "Acumula un valor numerico con cada validación manual."}
                  </p>
                </div>
                <div className="space-y-2">
                  <Label>Valor Requisito</Label>
                  <Input
                    type="number" min="1"
                    value={formData.requisito_valor}
                    onChange={(e) => setFormData({ ...formData, requisito_valor: parseInt(e.target.value) || 1 })}
                    disabled={!showNumericField}
                    data-testid="badge-requisito-valor-input"
                  />
                  {!showNumericField && <p className="text-xs text-muted-foreground">No aplica para este tipo</p>}
                </div>
              </div>

              <div className="flex items-center justify-between">
                <Label>Badge Activo</Label>
                <Switch checked={formData.activo} onCheckedChange={(checked) => setFormData({ ...formData, activo: checked })} data-testid="badge-activo-switch" />
              </div>
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={() => setShowDialog(false)}>Cancelar</Button>
              <Button onClick={handleSubmit} data-testid="submit-badge-btn">{editingBadge ? "Guardar Cambios" : "Crear Badge"}</Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* Categorias / Familias Dialog */}
        <Dialog open={showCatFamDialog} onOpenChange={setShowCatFamDialog}>
          <DialogContent className="max-w-md max-h-[80vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Categorias y Familias</DialogTitle>
            </DialogHeader>
            <div className="space-y-6">
              {/* Categories */}
              <div>
                <Label className="text-base font-semibold mb-3 block">Categorias</Label>
                <div className="flex gap-2 mb-3">
                  <Input value={newCatName} onChange={(e) => setNewCatName(e.target.value)} placeholder="Nueva categoria..." onKeyDown={(e) => e.key === "Enter" && createCategory()} data-testid="new-category-input" />
                  <Button size="sm" onClick={createCategory} data-testid="add-category-btn"><Plus className="w-4 h-4" /></Button>
                </div>
                <div className="space-y-1 max-h-40 overflow-y-auto">
                  {categories.map((c) => (
                    <div key={c.category_id} className="flex items-center justify-between px-3 py-2 bg-muted rounded" data-testid={`category-item-${c.category_id}`}>
                      <span className="text-sm">{c.nombre}</span>
                      <button onClick={() => deleteCategory(c.category_id)} className="text-muted-foreground hover:text-destructive"><X className="w-4 h-4" /></button>
                    </div>
                  ))}
                  {categories.length === 0 && <p className="text-sm text-muted-foreground text-center py-2">Sin categorias</p>}
                </div>
              </div>
              {/* Families */}
              <div>
                <Label className="text-base font-semibold mb-3 block">Familias</Label>
                <div className="flex gap-2 mb-3">
                  <Input value={newFamName} onChange={(e) => setNewFamName(e.target.value)} placeholder="Nueva familia..." onKeyDown={(e) => e.key === "Enter" && createFamily()} data-testid="new-family-input" />
                  <Button size="sm" onClick={createFamily} data-testid="add-family-btn"><Plus className="w-4 h-4" /></Button>
                </div>
                <div className="space-y-1 max-h-40 overflow-y-auto">
                  {families.map((f) => (
                    <div key={f.family_id} className="flex items-center justify-between px-3 py-2 bg-muted rounded" data-testid={`family-item-${f.family_id}`}>
                      <span className="text-sm">{f.nombre}</span>
                      <button onClick={() => deleteFamily(f.family_id)} className="text-muted-foreground hover:text-destructive"><X className="w-4 h-4" /></button>
                    </div>
                  ))}
                  {families.length === 0 && <p className="text-sm text-muted-foreground text-center py-2">Sin familias</p>}
                </div>
              </div>
            </div>
            <DialogFooter>
              <Button onClick={() => setShowCatFamDialog(false)}>Cerrar</Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </main>
    </div>
  );
}
