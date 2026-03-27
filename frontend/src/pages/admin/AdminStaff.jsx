import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../../components/Navbar";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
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
import { ArrowLeft, UserPlus, Trash2, Users, Shield } from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function AdminStaff() {
  const navigate = useNavigate();
  const [staff, setStaff] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [formData, setFormData] = useState({
    nombre: "", apellido: "", email: "", telefono: "", password: ""
  });
  const [creating, setCreating] = useState(false);

  useEffect(() => { fetchStaff(); }, []);

  const fetchStaff = async () => {
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/users/staff`, {
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (response.ok) {
        setStaff(await response.json());
      }
    } catch (error) {
      console.error("Error:", error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!formData.nombre || !formData.email || !formData.password) {
      toast.error("Completa los campos obligatorios");
      return;
    }
    setCreating(true);
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/users/staff`, {
        method: "POST",
        credentials: "include",
        headers: { 
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {})
        },
        body: JSON.stringify(formData),
      });
      if (response.ok) {
        toast.success("Staff creado exitosamente");
        setShowCreateDialog(false);
        setFormData({ nombre: "", apellido: "", email: "", telefono: "", password: "" });
        fetchStaff();
      } else {
        const err = await response.json().catch(() => ({}));
        toast.error(err.detail || "Error al crear staff");
      }
    } catch (error) {
      toast.error("Error de conexion");
    } finally {
      setCreating(false);
    }
  };

  const handleDelete = async (userId, name) => {
    if (!window.confirm(`Eliminar a ${name}?`)) return;
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/users/staff/${userId}`, {
        method: "DELETE",
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (response.ok) {
        toast.success("Staff eliminado");
        fetchStaff();
      } else {
        toast.error("Error al eliminar");
      }
    } catch (error) {
      toast.error("Error de conexion");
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
              <h1 className="text-2xl md:text-3xl font-bold" data-testid="staff-title">Gestion de Staff</h1>
              <p className="text-muted-foreground text-sm">{staff.length} miembros de staff</p>
            </div>
          </div>

          <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
            <DialogTrigger asChild>
              <Button className="rounded-full" data-testid="create-staff-btn">
                <UserPlus className="w-4 h-4 mr-2" /> Crear Staff
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Nuevo miembro de Staff</DialogTitle>
              </DialogHeader>
              <form onSubmit={handleCreate} className="space-y-4 mt-4">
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
                  <Label htmlFor="password">Contrasena *</Label>
                  <Input id="password" type="password" value={formData.password} onChange={(e) => setFormData({...formData, password: e.target.value})} data-testid="staff-password-input" />
                </div>
                <Button type="submit" className="w-full rounded-full" disabled={creating} data-testid="staff-submit-btn">
                  {creating ? "Creando..." : "Crear Staff"}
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
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="text-xs px-2 py-1 bg-muted rounded-full">Staff</span>
                      <p className="text-xs text-muted-foreground hidden sm:block">
                        {s.created_at ? new Date(s.created_at).toLocaleDateString("es-MX") : ""}
                      </p>
                      <Button variant="ghost" size="icon" className="text-destructive hover:text-destructive rounded-full" onClick={() => handleDelete(s.user_id, s.nombre)} data-testid={`delete-staff-${s.user_id}`}>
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
