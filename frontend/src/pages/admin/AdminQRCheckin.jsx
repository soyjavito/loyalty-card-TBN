import { useState, useEffect, useRef } from "react";
import Navbar from "../../components/Navbar";
import CheckinSuccessOverlay from "../../components/CheckinSuccessOverlay";
import CheckinErrorOverlay from "../../components/CheckinErrorOverlay";
import { Card, CardContent } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "../../components/ui/dialog";
import { toast } from "sonner";
import { QrCode, Camera, CheckCircle2, XCircle, User, TrendingUp } from "lucide-react";
import { BrowserMultiFormatReader } from "@zxing/browser";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function AdminQRCheckin() {
  const [isScanning, setIsScanning] = useState(false);
  const [lastCheckin, setLastCheckin] = useState(null);
  const [recentCheckins, setRecentCheckins] = useState([]);
  const [error, setError] = useState(null);
  const [showSuccessOverlay, setShowSuccessOverlay] = useState(false);
  const [successData, setSuccessData] = useState(null);
  const [showErrorOverlay, setShowErrorOverlay] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const videoRef = useRef(null);
  const codeReaderRef = useRef(null);
  const streamRef = useRef(null);

  useEffect(() => {
    fetchRecentCheckins();
    return () => {
      stopScanning();
    };
  }, []);

  const fetchRecentCheckins = async () => {
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/checkins/`, {
        credentials: "include",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (response.ok) {
        const data = await response.json();
        // Get last 10 checkins
        setRecentCheckins(data.slice(0, 10));
      }
    } catch (error) {
      console.error("Error fetching checkins:", error);
    }
  };

  const startScanning = async () => {
    setError(null);
    setIsScanning(true);
    
    try {
      codeReaderRef.current = new BrowserMultiFormatReader();
      
      const videoInputDevices = await BrowserMultiFormatReader.listVideoInputDevices();
      
      if (videoInputDevices.length === 0) {
        throw new Error("No se encontró ninguna cámara");
      }
      
      // Prefer back camera on mobile
      const selectedDevice = videoInputDevices.find(device => 
        device.label.toLowerCase().includes("back") || 
        device.label.toLowerCase().includes("trasera") ||
        device.label.toLowerCase().includes("rear")
      ) || videoInputDevices[0];
      
      // Get video stream with better constraints for QR scanning
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          deviceId: selectedDevice.deviceId,
          facingMode: "environment",
          width: { ideal: 1280 },
          height: { ideal: 720 },
          focusMode: "continuous",
        }
      });
      
      // Store stream reference for tap-to-focus
      streamRef.current = stream;
      
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      
      const controls = await codeReaderRef.current.decodeFromVideoDevice(
        selectedDevice.deviceId,
        videoRef.current,
        async (result, err) => {
          if (result) {
            const qrData = result.getText();
            await handleQRScan(qrData);
          }
        }
      );
      
      // Store the controls to stop later
      codeReaderRef.current.controls = controls;
    } catch (err) {
      console.error("Error starting scanner:", err);
      setError(err.message || "Error al iniciar la cámara");
      setIsScanning(false);
    }
  };

  const stopScanning = () => {
    if (codeReaderRef.current) {
      // Stop the video stream
      if (codeReaderRef.current.controls) {
        codeReaderRef.current.controls.stop();
      }
      // Also stop any video tracks
      if (videoRef.current && videoRef.current.srcObject) {
        const tracks = videoRef.current.srcObject.getTracks();
        tracks.forEach(track => track.stop());
        videoRef.current.srcObject = null;
      }
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop());
        streamRef.current = null;
      }
      codeReaderRef.current = null;
    }
    setIsScanning(false);
  };

  // Tap to focus functionality
  const handleTapToFocus = async () => {
    try {
      if (streamRef.current) {
        const track = streamRef.current.getVideoTracks()[0];
        if (track && track.getCapabilities) {
          const capabilities = track.getCapabilities();
          if (capabilities.focusMode && capabilities.focusMode.includes('manual')) {
            await track.applyConstraints({
              advanced: [{ focusMode: 'manual' }]
            });
            // Brief delay then switch back to continuous
            setTimeout(async () => {
              try {
                await track.applyConstraints({
                  advanced: [{ focusMode: 'continuous' }]
                });
              } catch (e) {
                console.log('Could not refocus:', e);
              }
            }, 500);
          }
        }
      }
    } catch (error) {
      console.log('Tap to focus not supported:', error);
    }
  };

  const handleQRScan = async (qrData) => {
    // Stop scanning temporarily to prevent multiple scans
    stopScanning();
    
    const token = localStorage.getItem("session_token");
    try {
      const response = await fetch(`${API}/checkins/qr`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        credentials: "include",
        body: JSON.stringify({ qr_data: qrData }),
      });

      const data = await response.json();
      
      if (response.ok) {
        // Show success overlay
        setSuccessData({
          userName: `${data.user.nombre} ${data.user.apellido}`,
          userLevel: data.new_level || `Nivel ${data.user.nivel_actual}`,
          totalCheckins: data.user.total_checkins
        });
        setShowSuccessOverlay(true);
        setLastCheckin(data);
        fetchRecentCheckins();
      } else {
        // Show error overlay with specific message
        setErrorMessage(data.detail || "Error al registrar check-in");
        setShowErrorOverlay(true);
      }
    } catch (err) {
      console.error("Network error:", err);
      setErrorMessage("Error de conexión con el servidor");
      setShowErrorOverlay(true);
    }
  };

  const handleCloseResult = () => {
    setLastCheckin(null);
    setError(null);
  };

  const handleCloseSuccessOverlay = () => {
    setShowSuccessOverlay(false);
    setSuccessData(null);
  };

  const handleCloseErrorOverlay = () => {
    setShowErrorOverlay(false);
    setErrorMessage("");
  };

  return (
    <div className="min-h-screen bg-white" data-testid="admin-qr-checkin-page">
      <Navbar />

      {/* Success Overlay */}
      <CheckinSuccessOverlay
        isVisible={showSuccessOverlay}
        userName={successData?.userName}
        userLevel={successData?.userLevel}
        totalCheckins={successData?.totalCheckins}
        onClose={handleCloseSuccessOverlay}
      />

      {/* Error Overlay */}
      <CheckinErrorOverlay
        isVisible={showErrorOverlay}
        errorMessage={errorMessage}
        onClose={handleCloseErrorOverlay}
      />

      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold  mb-2">Check-in por QR</h1>
          <p className="text-muted-foreground">Escanea el código QR de la tarjeta del alumno</p>
        </div>

        {/* Scanner Card */}
        <Card className="mb-8">
          <CardContent className="p-6">
            {!isScanning ? (
              <div className="text-center py-12">
                <div className="w-24 h-24 rounded-full bg-black/5 flex items-center justify-center mx-auto mb-6">
                  <QrCode className="w-12 h-12" />
                </div>
                <Button
                  size="lg"
                  className="rounded-full"
                  onClick={startScanning}
                  data-testid="start-scan-btn"
                >
                  <Camera className="w-5 h-5 mr-2" />
                  Iniciar Escáner
                </Button>
              </div>
            ) : (
              <div className="space-y-4">
                {/* Video scanner - 60% of viewport height */}
                <div 
                  className="relative bg-black rounded-2xl overflow-hidden mx-auto"
                  style={{ height: '60vh', maxWidth: '100%' }}
                  onClick={handleTapToFocus}
                >
                  <video
                    ref={videoRef}
                    className="w-full h-full object-cover"
                    playsInline
                    autoPlay
                    muted
                  />
                  {/* Scan overlay */}
                  <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                    <div className="w-64 h-64 border-2 border-white/50 rounded-lg relative">
                      <div className="absolute top-0 left-0 w-8 h-8 border-t-4 border-l-4 border-white rounded-tl-lg" />
                      <div className="absolute top-0 right-0 w-8 h-8 border-t-4 border-r-4 border-white rounded-tr-lg" />
                      <div className="absolute bottom-0 left-0 w-8 h-8 border-b-4 border-l-4 border-white rounded-bl-lg" />
                      <div className="absolute bottom-0 right-0 w-8 h-8 border-b-4 border-r-4 border-white rounded-br-lg" />
                    </div>
                  </div>
                  {/* Tap to focus hint */}
                  <div className="absolute bottom-4 left-0 right-0 text-center">
                    <span className="bg-black/50 text-white text-xs px-3 py-1 rounded-full">
                      Toca para enfocar
                    </span>
                  </div>
                </div>
                <div className="flex justify-center">
                  <Button
                    variant="outline"
                    className="rounded-full"
                    onClick={stopScanning}
                    data-testid="stop-scan-btn"
                  >
                    Detener Escáner
                  </Button>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Recent Check-ins */}
        <Card>
          <CardContent className="p-6">
            <h2 className="text-lg font-semibold mb-4">Check-ins Recientes</h2>
            {recentCheckins.length === 0 ? (
              <p className="text-center text-muted-foreground py-8">
                No hay check-ins recientes
              </p>
            ) : (
              <div className="space-y-3">
                {recentCheckins.map((checkin) => (
                  <div
                    key={checkin.checkin_id}
                    className="flex items-center justify-between p-3 bg-muted/30 rounded-lg"
                    data-testid={`checkin-${checkin.checkin_id}`}
                  >
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-full bg-black text-white flex items-center justify-center">
                        <CheckCircle2 className="w-5 h-5" />
                      </div>
                      <div>
                        <p className="font-medium text-sm">{checkin.user_id}</p>
                        <p className="text-xs text-muted-foreground">
                          {new Date(checkin.created_at).toLocaleString("es-ES")}
                        </p>
                      </div>
                    </div>
                    {checkin.method === "qr" && (
                      <span className="px-2 py-1 bg-black text-white text-xs rounded-full">
                        QR
                      </span>
                    )}
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Success Dialog */}
        <Dialog open={!!lastCheckin} onOpenChange={handleCloseResult}>
          <DialogContent className="max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle className="flex items-center gap-2 text-green-600">
                <CheckCircle2 className="w-6 h-6" />
                ¡Check-in Exitoso!
              </DialogTitle>
              <DialogDescription>
                El check-in se ha registrado correctamente
              </DialogDescription>
            </DialogHeader>
            
            {lastCheckin && (
              <div className="space-y-4 mt-4">
                <div className="flex items-center gap-4 p-4 bg-muted/30 rounded-lg">
                  <div className="w-16 h-16 rounded-full bg-black text-white flex items-center justify-center">
                    <User className="w-8 h-8" />
                  </div>
                  <div>
                    <p className="text-xl font-bold">
                      {lastCheckin.user.nombre} {lastCheckin.user.apellido}
                    </p>
                    <p className="text-muted-foreground">
                      {lastCheckin.user.numero_socio}
                    </p>
                  </div>
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div className="p-4 bg-muted/30 rounded-lg text-center">
                    <p className="text-3xl font-bold">{lastCheckin.user.total_checkins}</p>
                    <p className="text-sm text-muted-foreground">Total Visitas</p>
                  </div>
                  <div className="p-4 bg-muted/30 rounded-lg text-center">
                    <p className="text-3xl font-bold">Nivel {lastCheckin.user.nivel_actual}</p>
                    <p className="text-sm text-muted-foreground">Nivel Actual</p>
                  </div>
                </div>
                
                {lastCheckin.level_up && (
                  <div className="p-4 bg-green-50 border border-green-200 rounded-lg flex items-center gap-3">
                    <TrendingUp className="w-8 h-8 text-green-600" />
                    <div>
                      <p className="font-bold text-green-800">¡Subió de Nivel!</p>
                      <p className="text-green-600">Ahora es {lastCheckin.new_level}</p>
                    </div>
                  </div>
                )}
                
                <Button
                  className="w-full rounded-full"
                  onClick={() => {
                    handleCloseResult();
                    startScanning();
                  }}
                  data-testid="scan-another-btn"
                >
                  <QrCode className="w-4 h-4 mr-2" />
                  Escanear Otro
                </Button>
              </div>
            )}
          </DialogContent>
        </Dialog>

        {/* Error Dialog */}
        <Dialog open={!!error && !lastCheckin} onOpenChange={() => setError(null)}>
          <DialogContent className="max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle className="flex items-center gap-2 text-red-600">
                <XCircle className="w-6 h-6" />
                Error
              </DialogTitle>
            </DialogHeader>
            <p className="text-muted-foreground">{error}</p>
            <div className="flex gap-2 mt-4">
              <Button
                variant="outline"
                className="flex-1 rounded-full"
                onClick={() => setError(null)}
              >
                Cerrar
              </Button>
              <Button
                className="flex-1 rounded-full"
                onClick={() => {
                  setError(null);
                  startScanning();
                }}
              >
                Reintentar
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      </main>
    </div>
  );
}
