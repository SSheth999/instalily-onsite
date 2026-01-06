/**
 * Progress Bar Component
 */

import { motion } from 'framer-motion';

interface ProgressProps {
  value: number;
  max?: number;
  className?: string;
}

export const Progress = ({ value, max = 100, className = '' }: ProgressProps) => {
  const percentage = Math.min((value / max) * 100, 100);
  
  const getColor = (val: number) => {
    if (val >= 80) return 'from-green-500 to-emerald-500';
    if (val >= 60) return 'from-blue-500 to-cyan-500';
    if (val >= 40) return 'from-yellow-500 to-orange-500';
    return 'from-red-500 to-pink-500';
  };

  return (
    <div className={`w-full bg-gray-200/50 rounded-full h-3 overflow-hidden shadow-inner ${className}`}>
      <motion.div
        initial={{ width: 0 }}
        animate={{ width: `${percentage}%` }}
        transition={{ duration: 1, ease: "easeOut" }}
        className={`h-full bg-gradient-to-r ${getColor(value)} rounded-full shadow-lg`}
      />
    </div>
  );
};

