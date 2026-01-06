/**
 * Talking Points Component
 */

import { Copy, Check } from 'lucide-react';
import { useState } from 'react';
import { motion } from 'framer-motion';
import type { TalkingPoint } from '../types';

interface TalkingPointsProps {
  points: TalkingPoint[];
}

export const TalkingPoints = ({ points }: TalkingPointsProps) => {
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);

  const copyToClipboard = async (text: string, index: number) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedIndex(index);
      setTimeout(() => setCopiedIndex(null), 2000);
    } catch (err) {
      console.error('Failed to copy:', err);
    }
  };

  const getConfidenceColor = (confidence: string) => {
    switch (confidence) {
      case 'high': return 'bg-green-100 text-green-800 border-green-300';
      case 'medium': return 'bg-yellow-100 text-yellow-800 border-yellow-300';
      case 'low': return 'bg-orange-100 text-orange-800 border-orange-300';
      default: return 'bg-gray-100 text-gray-800 border-gray-300';
    }
  };

  return (
    <div className="space-y-5" style={{ fontFamily: 'Roboto, sans-serif' }}>
      <motion.h3
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="text-xl font-bold text-gray-900 mb-6 flex items-center gap-3"
        style={{ fontFamily: 'Roboto, sans-serif', fontWeight: 700 }}
      >
        <span className="w-1.5 h-8 bg-gradient-to-b from-blue-500 via-indigo-500 to-purple-500 rounded-full shadow-md"></span>
        Engagement Talking Points
      </motion.h3>
      
      {points.map((point, index) => (
        <motion.div
          key={index}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: index * 0.1 }}
          whileHover={{ scale: 1.02, y: -3, boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.1)' }}
          className="p-6 bg-gradient-to-br from-white via-blue-50/30 to-indigo-50/20 rounded-2xl border-2 border-blue-200/50 hover:border-blue-400 transition-all duration-300 shadow-lg hover:shadow-xl mb-5"
        >
          <div className="flex items-start justify-between">
            <div className="flex-1">
              <div className="flex items-center gap-3 mb-4">
                <span className="px-4 py-1.5 rounded-lg text-xs font-semibold border-2 bg-gradient-to-r from-blue-50 to-indigo-50 text-blue-700 border-blue-300 shadow-sm" style={{ fontFamily: 'Roboto, sans-serif' }}>
                  {point.category}
                </span>
                <span className={`px-4 py-1.5 rounded-lg text-xs font-semibold border-2 shadow-sm ${getConfidenceColor(point.confidence)}`} style={{ fontFamily: 'Roboto, sans-serif' }}>
                  {point.confidence} confidence
                </span>
              </div>
              
              <p className="text-gray-900 font-semibold mb-3 text-base leading-relaxed" style={{ fontFamily: 'Roboto, sans-serif', fontWeight: 500 }}>
                {point.point}
              </p>
              
              {point.rationale && (
                <div className="mt-4 pl-4 border-l-4 border-blue-300 bg-blue-50/50 rounded-r-lg p-3">
                  <p className="text-sm text-gray-700 italic leading-relaxed" style={{ fontFamily: 'Roboto, sans-serif' }}>
                    "{point.rationale}"
                  </p>
                </div>
              )}
            </div>
            
            <motion.button
              whileHover={{ scale: 1.1 }}
              whileTap={{ scale: 0.9 }}
              onClick={() => copyToClipboard(point.point, index)}
              className="ml-4 p-2 text-gray-400 hover:text-blue-600 transition-colors rounded-lg hover:bg-blue-50"
              title="Copy to clipboard"
            >
              {copiedIndex === index ? (
                <motion.div
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ type: "spring" }}
                >
                  <Check className="w-5 h-5 text-green-600" />
                </motion.div>
              ) : (
                <Copy className="w-5 h-5" />
              )}
            </motion.button>
          </div>
        </motion.div>
      ))}
    </div>
  );
};

