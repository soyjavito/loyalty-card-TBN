import { useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { CheckCircle2 } from "lucide-react";

// Function to play success sound using Web Audio API
const playSuccessSound = () => {
  try {
    const audioContext = new (window.AudioContext || window.webkitAudioContext)();
    
    // Create a pleasant success chime (two-tone)
    const playTone = (frequency, startTime, duration) => {
      const oscillator = audioContext.createOscillator();
      const gainNode = audioContext.createGain();
      
      oscillator.connect(gainNode);
      gainNode.connect(audioContext.destination);
      
      oscillator.frequency.value = frequency;
      oscillator.type = 'sine';
      
      gainNode.gain.setValueAtTime(0, startTime);
      gainNode.gain.linearRampToValueAtTime(0.3, startTime + 0.02);
      gainNode.gain.linearRampToValueAtTime(0, startTime + duration);
      
      oscillator.start(startTime);
      oscillator.stop(startTime + duration);
    };
    
    const now = audioContext.currentTime;
    // Play a pleasant two-tone chime (C5 and E5)
    playTone(523.25, now, 0.15);        // C5
    playTone(659.25, now + 0.1, 0.2);   // E5
    playTone(783.99, now + 0.2, 0.3);   // G5
  } catch (error) {
    console.log('Audio not supported:', error);
  }
};

export default function CheckinSuccessOverlay({ 
  isVisible, 
  userName, 
  userLevel,
  totalCheckins,
  onClose 
}) {
  useEffect(() => {
    if (isVisible) {
      // Play success sound
      playSuccessSound();

      // Auto close after 3 seconds
      const timer = setTimeout(() => {
        onClose?.();
      }, 3000);

      return () => clearTimeout(timer);
    }
  }, [isVisible, onClose]);

  return (
    <>
      {/* Hidden audio element */}
      <audio ref={audioRef} src={SUCCESS_SOUND} preload="auto" />
      
      <AnimatePresence>
        {isVisible && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.3 }}
            className="fixed inset-0 z-[100] flex items-center justify-center bg-green-500"
            onClick={onClose}
            data-testid="checkin-success-overlay"
          >
            <motion.div
              initial={{ scale: 0.5, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.5, opacity: 0 }}
              transition={{ 
                type: "spring", 
                stiffness: 300, 
                damping: 20,
                delay: 0.1 
              }}
              className="text-center text-white px-8"
            >
              {/* Large checkmark with animation */}
              <motion.div
                initial={{ scale: 0, rotate: -180 }}
                animate={{ scale: 1, rotate: 0 }}
                transition={{ 
                  type: "spring", 
                  stiffness: 200, 
                  damping: 15,
                  delay: 0.2 
                }}
                className="mb-8"
              >
                <div className="w-32 h-32 mx-auto bg-white/20 rounded-full flex items-center justify-center">
                  <CheckCircle2 className="w-24 h-24 text-white" strokeWidth={1.5} />
                </div>
              </motion.div>

              {/* Success text */}
              <motion.h1
                initial={{ y: 20, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                transition={{ delay: 0.4 }}
                className="text-4xl md:text-5xl font-bold font-['Syne'] mb-4"
              >
                ¡Check-in Validado!
              </motion.h1>

              {/* User info */}
              {userName && (
                <motion.div
                  initial={{ y: 20, opacity: 0 }}
                  animate={{ y: 0, opacity: 1 }}
                  transition={{ delay: 0.5 }}
                  className="space-y-2"
                >
                  <p className="text-2xl font-medium">{userName}</p>
                  {userLevel && (
                    <p className="text-lg opacity-90">Nivel: {userLevel}</p>
                  )}
                  {totalCheckins !== undefined && (
                    <p className="text-lg opacity-90">Total visitas: {totalCheckins}</p>
                  )}
                </motion.div>
              )}

              {/* Tap to close hint */}
              <motion.p
                initial={{ opacity: 0 }}
                animate={{ opacity: 0.7 }}
                transition={{ delay: 1 }}
                className="mt-8 text-sm"
              >
                Toca para cerrar
              </motion.p>
            </motion.div>

            {/* Animated circles in background */}
            <motion.div
              initial={{ scale: 0, opacity: 0.3 }}
              animate={{ scale: 4, opacity: 0 }}
              transition={{ duration: 1.5, repeat: Infinity, repeatDelay: 0.5 }}
              className="absolute w-32 h-32 bg-white rounded-full"
            />
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
