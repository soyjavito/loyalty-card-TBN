import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import { Card, CardContent } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Skeleton } from "../components/ui/skeleton";
import { ArrowLeft, FileText } from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function Terminos() {
  const navigate = useNavigate();
  const [config, setConfig] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => { fetchConfig(); }, []);

  const fetchConfig = async () => {
    const token = localStorage.getItem("session_token");
    const headers = token ? { Authorization: `Bearer ${token}` } : {};
    try {
      const response = await fetch(`${API}/config/`, { credentials: "include", headers });
      if (response.ok) setConfig(await response.json());
    } catch {
      console.error("Error fetching config");
    } finally {
      setIsLoading(false);
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-white"><Navbar />
        <main className="max-w-3xl mx-auto px-4 py-8 space-y-4">
          <Skeleton className="h-12 w-64 rounded-lg" />
          <Skeleton className="h-96 rounded-xl" />
        </main>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-white" data-testid="terminos-page">
      <Navbar />
      <main className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="flex items-center gap-4 mb-8">
          <Button variant="ghost" size="icon" className="rounded-full" onClick={() => navigate("/dashboard")} data-testid="terminos-back-btn">
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div>
            <h1 className="text-3xl font-bold">Términos y Condiciones</h1>
            <p className="text-muted-foreground">Reglas de uso de la tarjeta de fidelización</p>
          </div>
        </div>

        <Card data-testid="terminos-card">
          <CardContent className="p-6">
            {config?.terminos_condiciones ? (
              <div
                className="prose prose-sm max-w-none [&_ul]:list-disc [&_ul]:pl-5 [&_ol]:list-decimal [&_ol]:pl-5 [&_p]:mb-3 [&_h1]:text-xl [&_h1]:font-bold [&_h1]:mb-3 [&_h2]:text-lg [&_h2]:font-semibold [&_h2]:mb-2 [&_h3]:text-base [&_h3]:font-semibold [&_h3]:mb-2 [&_strong]:text-foreground [&_a]:text-blue-600 [&_a]:underline [&_li]:mb-1"
                style={{ overflowWrap: "break-word", wordBreak: "normal" }}
                dangerouslySetInnerHTML={{ __html: config.terminos_condiciones }}
                data-testid="terminos-content"
              />
            ) : (
              <div className="text-center py-12">
                <FileText className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
                <p className="text-lg font-medium mb-1">Sin contenido</p>
                <p className="text-muted-foreground text-sm">
                  Los términos y condiciones aún no han sido configurados.
                </p>
              </div>
            )}
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
