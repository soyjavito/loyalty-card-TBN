import { motion } from "framer-motion";
import * as Icons from "lucide-react";

export default function BadgeCard({ badge, earned = false, progress = 0, onClick }) {
  // Get icon dynamically
  const IconComponent = Icons[badge?.badge_icono || badge?.icono] || Icons.Award;
  
  const circumference = 2 * Math.PI * 45; // radius = 45
  const strokeDashoffset = circumference - (progress / 100) * circumference;

  return (
    <motion.div
      className={`relative cursor-pointer ${earned ? "badge-earned" : ""}`}
      whileHover={{ scale: 1.05 }}
      whileTap={{ scale: 0.95 }}
      onClick={onClick}
      data-testid={`badge-card-${badge?.badge_id || "unknown"}`}
    >
      <div className="flex flex-col items-center">
        {/* Badge circle with progress ring */}
        <div className="relative w-24 h-24">
          {/* Progress ring (SVG) */}
          <svg className="absolute inset-0 w-full h-full -rotate-90">
            {/* Background circle */}
            <circle
              cx="48"
              cy="48"
              r="45"
              fill="none"
              stroke={earned ? "#09090b" : "#e4e4e7"}
              strokeWidth="3"
              opacity="0.2"
            />
            {/* Progress circle */}
            {!earned && progress > 0 && (
              <circle
                cx="48"
                cy="48"
                r="45"
                fill="none"
                stroke="#09090b"
                strokeWidth="3"
                strokeLinecap="round"
                strokeDasharray={circumference}
                strokeDashoffset={strokeDashoffset}
                className="transition-all duration-500"
              />
            )}
            {/* Full circle when earned */}
            {earned && (
              <circle
                cx="48"
                cy="48"
                r="45"
                fill="none"
                stroke="#09090b"
                strokeWidth="3"
              />
            )}
          </svg>

          {/* Icon container */}
          <div
            className={`absolute inset-2 rounded-full flex items-center justify-center transition-all ${
              earned
                ? "bg-black text-white"
                : "bg-gray-100 text-gray-400"
            }`}
          >
            <IconComponent className="w-8 h-8" strokeWidth={1.5} />
          </div>

          {/* Lock overlay for unearned badges */}
          {!earned && progress === 0 && (
            <div className="absolute inset-2 rounded-full bg-gray-100/80 flex items-center justify-center">
              <Icons.Lock className="w-6 h-6 text-gray-400" strokeWidth={1.5} />
            </div>
          )}
        </div>

        {/* Badge name */}
        <p className={`mt-3 text-sm font-medium text-center ${earned ? "text-black" : "text-gray-400"}`}>
          {badge?.badge_nombre || badge?.nombre || "Badge"}
        </p>

        {/* Progress text */}
        {!earned && progress > 0 && (
          <p className="text-xs text-muted-foreground mt-1">
            {Math.round(progress)}% completado
          </p>
        )}

        {/* Earned date */}
        {earned && badge?.earned_at && (
          <p className="text-xs text-muted-foreground mt-1">
            {new Date(badge.earned_at).toLocaleDateString("es-MX", {
              day: "numeric",
              month: "short",
            })}
          </p>
        )}
      </div>
    </motion.div>
  );
}
