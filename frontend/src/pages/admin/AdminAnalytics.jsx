import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../../components/Navbar";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
import { Skeleton } from "../../components/ui/skeleton";
import { toast } from "sonner";
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, LineChart, Line
} from "recharts";
import { 
  TrendingUp, Users, Award, ArrowLeft, Activity, Calendar, UserCheck, Percent
} from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const CHART_COLORS = ["#1a1a2e", "#4a6cf7", "#6b7280", "#f59e0b", "#10b981", "#ef4444", "#8b5cf6"];

export default function AdminAnalytics() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    fetchAnalytics();
  }, []);

  const fetchAnalytics = async () => {
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/stats/analytics`, {
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (response.ok) {
        setData(await response.json());
      } else {
        toast.error("Error al cargar analytics");
      }
    } catch (error) {
      console.error("Error:", error);
      toast.error("Error de conexión");
    } finally {
      setIsLoading(false);
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-white">
        <Navbar />
        <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="space-y-6">
            <Skeleton className="h-10 w-64" />
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              {[...Array(4)].map((_, i) => <Skeleton key={i} className="h-28 rounded-xl" />)}
            </div>
            <Skeleton className="h-72 rounded-xl" />
          </div>
        </main>
      </div>
    );
  }

  const retention = data?.retention || {};
  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload?.length) {
      return (
        <div className="bg-white border border-border rounded-lg px-3 py-2 shadow-lg">
          <p className="text-sm font-medium">{label}</p>
          <p className="text-sm text-muted-foreground">{payload[0].value} check-ins</p>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="min-h-screen bg-white" data-testid="admin-analytics-page">
      <Navbar />
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex items-center gap-4 mb-8">
          <Button variant="ghost" size="icon" onClick={() => navigate("/dashboard")} className="rounded-full">
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div>
            <h1 className="text-2xl md:text-3xl font-bold" data-testid="analytics-title">Analytics</h1>
            <p className="text-muted-foreground text-sm">Metricas detalladas del estudio</p>
          </div>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <Card data-testid="kpi-total-alumnos">
            <CardContent className="pt-5 pb-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-black/5 rounded-lg"><Users className="w-5 h-5" /></div>
                <div>
                  <p className="text-2xl font-bold">{retention.total_alumnos}</p>
                  <p className="text-xs text-muted-foreground">Total alumnos</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card data-testid="kpi-active-monthly">
            <CardContent className="pt-5 pb-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-black/5 rounded-lg"><UserCheck className="w-5 h-5" /></div>
                <div>
                  <p className="text-2xl font-bold">{retention.active_monthly}</p>
                  <p className="text-xs text-muted-foreground">Activos (30d)</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card data-testid="kpi-retention-monthly">
            <CardContent className="pt-5 pb-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-black/5 rounded-lg"><Percent className="w-5 h-5" /></div>
                <div>
                  <p className="text-2xl font-bold">{retention.monthly_rate}%</p>
                  <p className="text-xs text-muted-foreground">Retencion mensual</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card data-testid="kpi-new-signups">
            <CardContent className="pt-5 pb-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-black/5 rounded-lg"><TrendingUp className="w-5 h-5" /></div>
                <div>
                  <p className="text-2xl font-bold">{data?.new_signups_30d}</p>
                  <p className="text-xs text-muted-foreground">Nuevos (30d)</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
          {/* Check-ins Trend */}
          <Card data-testid="chart-checkins-trend">
            <CardHeader className="pb-2">
              <CardTitle className="text-base flex items-center gap-2">
                <Activity className="w-4 h-4" /> Check-ins ultimos 30 dias
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={250}>
                <LineChart data={data?.checkins_trend || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} interval={4} />
                  <YAxis tick={{ fontSize: 11 }} allowDecimals={false} />
                  <Tooltip content={<CustomTooltip />} />
                  <Line type="monotone" dataKey="count" stroke="#1a1a2e" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          {/* Check-ins by Day of Week */}
          <Card data-testid="chart-checkins-weekday">
            <CardHeader className="pb-2">
              <CardTitle className="text-base flex items-center gap-2">
                <Calendar className="w-4 h-4" /> Check-ins por dia de la semana
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={data?.checkins_by_weekday || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis dataKey="day" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 11 }} allowDecimals={false} />
                  <Tooltip content={<CustomTooltip />} />
                  <Bar dataKey="count" fill="#1a1a2e" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
          {/* Level Distribution */}
          <Card data-testid="chart-level-distribution">
            <CardHeader className="pb-2">
              <CardTitle className="text-base flex items-center gap-2">
                <Users className="w-4 h-4" /> Distribucion por nivel
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={220}>
                <PieChart>
                  <Pie
                    data={data?.level_distribution || []}
                    cx="50%"
                    cy="50%"
                    innerRadius={50}
                    outerRadius={80}
                    paddingAngle={3}
                    dataKey="value"
                    label={({ name, value }) => `${name}: ${value}`}
                  >
                    {(data?.level_distribution || []).map((entry, i) => (
                      <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          {/* Top Alumnos */}
          <Card className="lg:col-span-2" data-testid="top-alumnos">
            <CardHeader className="pb-2">
              <CardTitle className="text-base flex items-center gap-2">
                <Award className="w-4 h-4" /> Top 10 alumnos
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-2 max-h-[250px] overflow-y-auto">
                {(data?.top_alumnos || []).map((a, i) => (
                  <div key={a.user_id} className="flex items-center justify-between py-2 px-3 rounded-lg hover:bg-muted/50">
                    <div className="flex items-center gap-3">
                      <span className="w-6 h-6 bg-black text-white rounded-full flex items-center justify-center text-xs font-bold">
                        {i + 1}
                      </span>
                      <div>
                        <p className="text-sm font-medium">{a.nombre} {a.apellido}</p>
                        <p className="text-xs text-muted-foreground">{a.nivel_nombre}</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-sm font-bold">{a.total_checkins}</p>
                      <p className="text-xs text-muted-foreground">visitas total</p>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Badge Stats */}
        <Card data-testid="badge-stats">
          <CardHeader className="pb-2">
            <CardTitle className="text-base flex items-center gap-2">
              <Award className="w-4 h-4" /> Badges - Tasa de obtencion
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {(data?.badge_stats || []).map((b) => (
                <div key={b.badge_id} className="flex items-center gap-4">
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium truncate">{b.name}</p>
                    <p className="text-xs text-muted-foreground">{b.earned_count} de {b.total_alumnos} alumnos</p>
                  </div>
                  <div className="w-32 bg-muted rounded-full h-2 overflow-hidden">
                    <div className="bg-black h-full rounded-full transition-all" style={{ width: `${b.percentage}%` }} />
                  </div>
                  <span className="text-sm font-medium w-12 text-right">{b.percentage}%</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
