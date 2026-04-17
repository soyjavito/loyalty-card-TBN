import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import { Card, CardContent } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Skeleton } from "../components/ui/skeleton";
import { CalendarDays, ArrowLeft, QrCode, UserCheck } from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function MisVisitas() {
  const navigate = useNavigate();
  const [checkins, setCheckins] = useState([]);
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    const token = localStorage.getItem("session_token");
    const headers = token ? { Authorization: `Bearer ${token}` } : {};
    try {
      const [userRes, checkinsRes] = await Promise.all([
        fetch(`${API}/auth/me`, { credentials: "include", headers }),
        fetch(`${API}/checkins/`, { credentials: "include", headers }),
      ]);
      if (userRes.ok) setUser(await userRes.json());
      if (checkinsRes.ok) setCheckins(await checkinsRes.json());
    } catch {
      console.error("Error fetching data");
    } finally {
      setIsLoading(false);
    }
  };

  // Group checkins by month
  const groupedByMonth = {};
  checkins.forEach((c) => {
    const d = new Date(c.created_at);
    const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
    const label = d.toLocaleDateString("es-MX", { month: "long", year: "numeric" });
    if (!groupedByMonth[key]) groupedByMonth[key] = { label, items: [] };
    groupedByMonth[key].items.push(c);
  });
  const months = Object.entries(groupedByMonth).sort(([a], [b]) => b.localeCompare(a));

  if (isLoading) {
    return (
      <div className="min-h-screen bg-white"><Navbar />
        <main className="max-w-3xl mx-auto px-4 py-8 space-y-4">
          {[...Array(5)].map((_, i) => <Skeleton key={i} className="h-16 rounded-lg" />)}
        </main>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-white" data-testid="mis-visitas-page">
      <Navbar />
      <main className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex items-center gap-4 mb-8">
          <Button variant="ghost" size="icon" className="rounded-full" onClick={() => navigate("/dashboard")}>
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div>
            <h1 className="text-3xl font-bold">Mis Visitas</h1>
            <p className="text-muted-foreground">Historial completo desde tu alta</p>
          </div>
        </div>

        {/* Summary */}
        <div className="grid grid-cols-3 gap-4 mb-8">
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-3xl font-bold">{user?.total_checkins || 0}</p>
              <p className="text-xs text-muted-foreground uppercase tracking-wider">Total</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-3xl font-bold">{user?.cycle_info?.checkins_periodo ?? user?.checkins_periodo ?? 0}</p>
              <p className="text-xs text-muted-foreground uppercase tracking-wider">Período actual</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <p className="text-3xl font-bold">{months.length}</p>
              <p className="text-xs text-muted-foreground uppercase tracking-wider">Meses activo</p>
            </CardContent>
          </Card>
        </div>

        {/* Checkins list grouped by month */}
        {checkins.length === 0 ? (
          <Card className="p-12 text-center">
            <CalendarDays className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
            <p className="text-lg font-medium">Sin visitas registradas</p>
            <p className="text-muted-foreground">Tus visitas apareceran aqui</p>
          </Card>
        ) : (
          <div className="space-y-8">
            {months.map(([key, { label, items }]) => (
              <div key={key}>
                <div className="flex items-center justify-between mb-3">
                  <h2 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground capitalize">{label}</h2>
                  <span className="text-xs bg-muted px-2 py-1 rounded-full">{items.length} visitas</span>
                </div>
                <Card>
                  <CardContent className="p-0 divide-y">
                    {items.map((checkin) => {
                      const date = new Date(checkin.created_at);
                      const isQR = checkin.method === "qr";
                      return (
                        <div key={checkin.checkin_id} className="flex items-center justify-between px-4 py-3" data-testid={`checkin-row-${checkin.checkin_id}`}>
                          <div className="flex items-center gap-3">
                            <div className="w-9 h-9 rounded-full bg-black/5 flex items-center justify-center">
                              {isQR ? <QrCode className="w-4 h-4" /> : <UserCheck className="w-4 h-4" />}
                            </div>
                            <div>
                              <p className="text-sm font-medium">
                                {date.toLocaleDateString("es-MX", { weekday: "long", day: "numeric", month: "long" })}
                              </p>
                              <p className="text-xs text-muted-foreground">
                                {date.toLocaleTimeString("es-MX", { hour: "2-digit", minute: "2-digit" })}
                                {isQR ? " · QR" : " · Manual"}
                              </p>
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </CardContent>
                </Card>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
