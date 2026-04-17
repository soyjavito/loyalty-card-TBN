import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../../components/Navbar";
import { Card, CardContent } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
import { Input } from "../../components/ui/input";
import { Label } from "../../components/ui/label";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "../../components/ui/dialog";
import { Skeleton } from "../../components/ui/skeleton";
import { toast } from "sonner";
import { ArrowLeft, UserPlus, Trash2, Shield, Pencil, Eye, EyeOff } from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

function PasswordInput({ id, value, onChange, testId }) {
  const [show, setShow] = useState(false);
  return (
    <div className="relative">
      <Input
        id={id}
        type={show ? "text" : "password"}
        value={value}
        onChange={onChange}
        data-testid={testId}
        className="pr-10"
      />
      <button
        type="button"
        onClick={() => setShow(!show)}
        className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
        data-testid={`${testId}-toggle`}
      >
        {show ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
      </button>
    </div>
  );
}

export default function AdminStaff() {
  const navigate = useNavigate();
  const [staff, setStaff] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [editingStaff, setEditingStaff] = useState(null);
  const [formData, setFormData] = useState({
    nombre: "", apellido: "", email: "", telefono: "", password: ""
  });
  const [saving, setSaving] = useState(false);

  const token = localStorage.getItem("session_token");
  const authHeaders = token ? { Authorization: `Bearer ${token}` } : {};

  useEffect(() => { fetchStaff(); }, []);

  const fetchStaff = async () => {
    try {
      const res = await fetch(`${API}/users/staff`, {
        credentials: "include",
        headers: authHeaders,
      });
      if (res.ok) setStaff(await res.json());
    } catch (err) {
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  };

  const resetForm = () => {
    setFormData({ nombre: "", apellido: "", email: "", telefono: "", password: "" });
    setEditingStaff(null);
  };

  const openCreate = () => {
    resetForm();
    setShowCreateDialog(true);
  };

  const openEdit = (s) => {
    setEditingStaff(s);
    setFormData({
      nombre: s.nombre || "",
      apellido: s.apellido || "",
      email: s.email || "",
      telefono: s.telefono || "",
      password: ""
    });
    setShowCreateDialog(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (!formData.nombre || !formData.email) {
      toast.error("Nombre y email son obligatorios");
      return;
    }
    if (!editingStaff && !formData.password) {
      toast.error("La contrasena es obligatoria para nuevos staff");
      return;
    }

    setSaving(true);
    try {
      const url = editingStaff
        ? `${API}/users/staff/${editingStaff.user_id}`
        : `${API}/users/staff`;
      const method = editingStaff ? "PUT" : "POST";

      const body = { ...formData };
      if (editingStaff && !body.password) delete body.password;

      const res = await fetch(url, {
        method,
        credentials: "include",
        headers: { "Content-Type": "application/json", ...authHeaders },
        body: JSON.stringify(body),
      });

      if (res.ok) {
        toast.success(editingStaff ? "Staff actualizado" : "Staff creado exitosamente");
        setShowCreateDialog(false);
        resetForm();
        fetchStaff();
      } else {
        const err = await res.json().catch(() => ({}));
        toast.error(err.detail || "Error al guardar");
      }
    } catch {
      toast.error("Error de conexión");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (userId, name) => {
    if (!window.confirm(`Eliminar a ${name}? Esta accion no se puede deshacer.`)) return;
    try {
      const res = await fetch(`${API}/users/staff/${userId}`, {
        method: "DELETE",
        credentials: "include",
        headers: authHeaders,
      });
      if (res.ok) {
        toast.success("Staff eliminado");
        setStaff(prev => prev.filter(s => s.user_id !== userId));
      } else {
        const err = await res.json().catch(() => ({}));
        toast.error(err.detail || "Error al eliminar");
      }
    } catch {
      toast.error("Error de conexión");
    }
  };

  return (
    <div className="min-h-screen bg-white" data-testid="admin-staff-page">
      <Navbar />
      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex items-center justify-between mb-8">
          <div className="flex items-center gap-4">
            <Button variant="ghost" size="icon" onClick={() => navigate("/admin/config")} className="rounded-full">
              <ArrowLeft className="w-5 h-5" />
            </Button>
            <div>
              <h1 className="text-2xl md:text-3xl font-bold" data-testid="staff-title">Gestión de Staff</h1>
              <p className="text-muted-foreground text-sm">{staff.length} miembros de staff</p>
            </div>
          </div>

          <Dialog open={showCreateDialog} onOpenChange={(open) => { setShowCreateDialog(open); if (!open) resetForm(); }}>
            <DialogTrigger asChild>
              <Button className="rounded-full" onClick={openCreate} data-testid="create-staff-btn">
                <UserPlus className="w-4 h-4 mr-2" /> Crear Staff
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>{editingStaff ? "Editar Staff" : "Nuevo miembro de Staff"}</DialogTitle>
              </DialogHeader>
              <form onSubmit={handleSave} className="space-y-4 mt-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label htmlFor="nombre">Nombre *</Label>
                    <Input id="nombre" value={formData.nombre} onChange={(e) => setFormData({...formData, nombre: e.target.value})} data-testid="staff-nombre-input" />
                  </div>
                  <div>
                    <Label htmlFor="apellido">Apellido</Label>
                    <Input id="apellido" value={formData.apellido} onChange={(e) => setFormData({...formData, apellido: e.target.value})} data-testid="staff-apellido-input" />
                  </div>
                </div>
                <div>
                  <Label htmlFor="email">Email *</Label>
                  <Input id="email" type="email" value={formData.email} onChange={(e) => setFormData({...formData, email: e.target.value})} data-testid="staff-email-input" />
                </div>
                <div>
                  <Label htmlFor="telefono">Telefono</Label>
                  <Input id="telefono" value={formData.telefono} onChange={(e) => setFormData({...formData, telefono: e.target.value})} data-testid="staff-telefono-input" />
                </div>
                <div>
                  <Label htmlFor="password">
                    {editingStaff ? "Nueva contrasena (dejar vacio para no cambiar)" : "Contrasena *"}
                  </Label>
                  <PasswordInput
                    id="password"
                    value={formData.password}
                    onChange={(e) => setFormData({...formData, password: e.target.value})}
                    testId="staff-password-input"
                  />
                </div>
                <Button type="submit" className="w-full rounded-full" disabled={saving} data-testid="staff-submit-btn">
                  {saving ? "Guardando..." : editingStaff ? "Guardar Cambios" : "Crear Staff"}
                </Button>
              </form>
            </DialogContent>
          </Dialog>
        </div>

        {isLoading ? (
          <div className="space-y-3">
            {[...Array(3)].map((_, i) => <Skeleton key={i} className="h-20 rounded-xl" />)}
          </div>
        ) : staff.length === 0 ? (
          <Card>
            <CardContent className="py-12 text-center">
              <Shield className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
              <p className="text-muted-foreground">No hay miembros de staff</p>
              <p className="text-sm text-muted-foreground mt-1">Crea el primer miembro usando el boton de arriba</p>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-3">
            {staff.map((s) => (
              <Card key={s.user_id} className="hover:shadow-sm transition-shadow" data-testid={`staff-card-${s.user_id}`}>
                <CardContent className="py-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                      <div className="w-10 h-10 bg-black text-white rounded-full flex items-center justify-center text-sm font-bold">
                        {(s.nombre?.[0] || "S").toUpperCase()}
                      </div>
                      <div>
                        <p className="font-medium">{s.nombre} {s.apellido}</p>
                        <p className="text-sm text-muted-foreground">{s.email}</p>
                        {s.telefono && <p className="text-xs text-muted-foreground">{s.telefono}</p>}
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs px-2 py-1 bg-muted rounded-full hidden sm:inline">Staff</span>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="rounded-full"
                        onClick={() => openEdit(s)}
                        data-testid={`edit-staff-${s.user_id}`}
                      >
                        <Pencil className="w-4 h-4" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="text-destructive hover:text-destructive hover:bg-destructive/10 rounded-full"
                        onClick={() => handleDelete(s.user_id, s.nombre)}
                        data-testid={`delete-staff-${s.user_id}`}
                      >
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
