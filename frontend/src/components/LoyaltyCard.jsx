import { useState } from "react";
import { motion } from "framer-motion";
import { QrCode, Download, CreditCard, Sparkles, Calendar } from "lucide-react";
import { Button } from "./ui/button";
import { QRCodeSVG } from "qrcode.react";

export default function LoyaltyCard({ user, levelInfo, cardDescription, cycleInfo, onDownloadWallet }) {
  const [isFlipped, setIsFlipped] = useState(false);
  
  const customStyle = levelInfo ? {
    name: levelInfo.nombre,
    bg: levelInfo.color_bg,
    text: levelInfo.color_text,
    border: levelInfo.color_border,
  } : {
    name: "Miembro",
    bg: "linear-gradient(135deg, #E6DACE 0%, #D4C5B5 100%)",
    text: "#5C4D3C",
    border: "#C7B299",
  };

  const handleFlip = () => {
    setIsFlipped(!isFlipped);
  };

  const memberSince = user?.created_at 
    ? new Date(user.created_at).toLocaleDateString("es-MX", { month: "long", year: "numeric" })
    : "2024";

  const daysRemaining = cycleInfo?.days_remaining ?? 0;
  // Use checkins_periodo (current cycle visits) instead of total_checkins
  const visitasDelPeriodo = cycleInfo?.checkins_periodo ?? user?.checkins_periodo ?? 0;

  return (
    <div className="w-full max-w-md mx-auto">
      <div
        className="flip-card cursor-pointer aspect-[1.586/1]"
        onClick={handleFlip}
        data-testid="loyalty-card"
      >
        <motion.div
          className="flip-card-inner w-full h-full"
          animate={{ rotateY: isFlipped ? 180 : 0 }}
          transition={{ duration: 0.6, ease: [0.4, 0, 0.2, 1] }}
          style={{ transformStyle: "preserve-3d" }}
        >
          {/* Front of card */}
          <div
            className="flip-card-front absolute w-full h-full rounded-2xl shadow-lg overflow-hidden noise-overlay"
            style={{
              background: customStyle.bg,
              border: `2px solid ${customStyle.border}`,
              backfaceVisibility: "hidden",
            }}
          >
            <div className="relative h-full p-6 flex flex-col justify-between" style={{ color: customStyle.text }}>
              {/* Header */}
              <div className="flex justify-between items-start">
                <div>
                  <img 
                    src="https://customer-assets.emergentagent.com/job_balance-nation/artifacts/lbh3iuuj_TBN%20Logo_Negro.png" 
                    alt="The Balance Nation"
                    className="h-5 w-auto opacity-80"
                  />
                  <h3 className="text-xl font-bold mt-2 font-garet">{customStyle.name}</h3>
                </div>
                <div className="flex items-center gap-1">
                  <Sparkles className="w-4 h-4" />
                  <span className="text-sm font-medium font-garet">{visitasDelPeriodo} visitas</span>
                </div>
              </div>

              {/* Member info */}
              <div>
                <p className="text-xs uppercase tracking-widest font-medium opacity-70 mb-1">Miembro</p>
                <h2 className="text-2xl font-bold">
                  {user?.nombre || "Usuario"} {user?.apellido || ""}
                </h2>
              </div>

              {/* Bottom info */}
              <div className="flex justify-between items-end">
                <div>
                  <p className="text-sm opacity-80 font-garet">{user?.numero_socio || "PIL-XXXXXX"}</p>
                  <div className="flex items-center gap-1.5 mt-1 opacity-70">
                    <Calendar className="w-3.5 h-3.5" />
                    <span className="text-xs">
                      Días para el siguiente periodo: <strong>{daysRemaining}</strong>
                    </span>
                  </div>
                </div>
                <div className="flex items-center gap-1 opacity-50">
                  <CreditCard className="w-4 h-4" />
                  <span className="text-xs">Voltear</span>
                </div>
              </div>
            </div>
          </div>

          {/* Back of card */}
          <div
            className="flip-card-back absolute w-full h-full rounded-2xl shadow-lg overflow-hidden noise-overlay"
            style={{
              background: customStyle.bg,
              border: `2px solid ${customStyle.border}`,
              backfaceVisibility: "hidden",
              transform: "rotateY(180deg)",
            }}
          >
            <div className="relative h-full p-6 flex flex-col justify-between" style={{ color: customStyle.text }}>
              {/* QR Code */}
              <div className="flex justify-center items-center flex-1">
                <div className="bg-white p-4 rounded-xl shadow-inner">
                  <QRCodeSVG 
                    value={user?.user_id || "guest"} 
                    size={128}
                    level="M"
                  />
                  <p className="text-xs text-center mt-2 text-gray-500 font-garet">{user?.numero_socio || "PIL-XXXXXX"}</p>
                </div>
              </div>

              {/* Description and info */}
              <div className="space-y-3">
                <p className="text-sm text-center opacity-80">
                  {levelInfo?.descripcion_tarjeta || cardDescription || "Tu tarjeta de fidelización. Acumula visitas y sube de nivel."}
                </p>
                <div className="flex justify-between items-center text-xs opacity-70 font-garet">
                  <span>Miembro desde {memberSince}</span>
                  <span>Nivel {customStyle.name}</span>
                </div>
              </div>
            </div>
          </div>
        </motion.div>
      </div>

      {/* Download button */}
      <div className="mt-6 flex justify-center">
        <Button
          variant="outline"
          className="rounded-full"
          onClick={(e) => {
            e.stopPropagation();
            onDownloadWallet?.();
          }}
          data-testid="download-wallet-btn"
        >
          <Download className="w-4 h-4 mr-2" />
          Agregar a Wallet
        </Button>
      </div>
    </div>
  );
}
