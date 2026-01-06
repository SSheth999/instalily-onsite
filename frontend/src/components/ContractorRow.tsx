/**
 * Contractor Row Component with Dropdown
 */

import { useState } from 'react';
import { ChevronDown, ChevronUp } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { InsightsDropdown } from './InsightsDropdown';
import type { Contractor } from '../types';

interface ContractorRowProps {
  contractor: Contractor;
}

export const ContractorRow = ({ contractor }: ContractorRowProps) => {
  const [isOpen, setIsOpen] = useState(false);

  const getTierColor = (tier?: string) => {
    switch (tier) {
      case 'Platinum': return 'bg-yellow-100 text-yellow-800 border-yellow-300';
      case 'Gold': return 'bg-amber-100 text-amber-800 border-amber-300';
      case 'Silver': return 'bg-gray-100 text-gray-800 border-gray-300';
      case 'Bronze': return 'bg-orange-100 text-orange-800 border-orange-300';
      default: return 'bg-gray-100 text-gray-800 border-gray-300';
    }
  };

  const getScoreColor = (score?: number) => {
    if (!score) return 'text-gray-500';
    if (score >= 90) return 'text-green-600 font-bold';
    if (score >= 80) return 'text-blue-600 font-semibold';
    if (score >= 70) return 'text-yellow-600';
    if (score >= 60) return 'text-orange-600';
    return 'text-red-600';
  };

  return (
    <motion.div
      whileHover={{ scale: 1.01, backgroundColor: 'rgba(249, 250, 251, 0.8)' }}
      className="border-b border-gray-200/50 transition-all duration-200 min-w-[800px]"
      style={{ fontFamily: 'Roboto, sans-serif' }}
    >
      <motion.div
        whileTap={{ scale: 0.99 }}
        className="flex items-center justify-between px-8 py-4 cursor-pointer"
        onClick={() => setIsOpen(!isOpen)}
      >
        <div className="flex-1 grid grid-cols-12 gap-4 items-center min-w-0">
          <div className="col-span-4 pl-4 min-w-0 pr-2">
            <div className="font-semibold text-base text-gray-900 mb-1 truncate" style={{ fontFamily: 'Roboto, sans-serif', fontWeight: 500 }} title={contractor.name}>
              {contractor.name}
            </div>
            <div className="text-sm text-gray-500 truncate" style={{ fontFamily: 'Roboto, sans-serif' }} title={contractor.city && contractor.state ? `${contractor.city}, ${contractor.state}` : 'Location not available'}>
              {contractor.city && contractor.state
                ? `${contractor.city}, ${contractor.state}`
                : 'Location not available'}
            </div>
          </div>
          
          <div className="col-span-2 flex items-center justify-center">
            {contractor.overall_score !== null && contractor.overall_score !== undefined ? (
              <span className={`text-base font-semibold ${getScoreColor(contractor.overall_score)}`} style={{ fontFamily: 'Roboto, sans-serif' }}>
                {contractor.overall_score.toFixed(1)}
              </span>
            ) : (
              <span className="text-gray-400 text-sm" style={{ fontFamily: 'Roboto, sans-serif' }}>N/A</span>
            )}
          </div>
          
          <div className="col-span-2 flex items-center justify-center">
            {contractor.lead_tier && (
              <span className={`px-3 py-1.5 rounded text-xs font-medium border ${getTierColor(contractor.lead_tier)}`} style={{ fontFamily: 'Roboto, sans-serif' }}>
                {contractor.lead_tier}
              </span>
            )}
          </div>
          
          <div className="col-span-2 flex items-center justify-center text-sm text-gray-600" style={{ fontFamily: 'Roboto, sans-serif' }}>
            {contractor.rating ? `⭐ ${contractor.rating.toFixed(1)}` : 'N/A'}
          </div>
          
          <div className="col-span-2 flex items-center justify-center text-sm text-gray-600" style={{ fontFamily: 'Roboto, sans-serif' }}>
            {contractor.review_count || 0} reviews
          </div>
        </div>
        
        <div className="ml-4 flex-shrink-0">
          {isOpen ? (
            <ChevronUp className="w-5 h-5 text-gray-400" />
          ) : (
            <ChevronDown className="w-5 h-5 text-gray-400" />
          )}
        </div>
      </motion.div>
      
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.4, ease: "easeInOut" }}
            className="overflow-hidden bg-gradient-to-br from-blue-50/50 to-indigo-50/50"
          >
            <motion.div
              initial={{ y: -10 }}
              animate={{ y: 0 }}
              transition={{ delay: 0.1 }}
              className="px-8 pb-6 pt-4"
            >
              <InsightsDropdown gafId={contractor.gaf_id} />
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
};

