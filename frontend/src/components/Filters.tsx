/**
 * Filters Component
 */

import { motion } from 'framer-motion';
import { Filter } from 'lucide-react';

interface FiltersProps {
  filters: {
    tier?: string;
    state?: string;
    city?: string;
    min_score?: number;
    max_score?: number;
  };
  onFiltersChange: (filters: any) => void;
}

export const Filters = ({ filters, onFiltersChange }: FiltersProps) => {
  const updateFilter = (key: string, value: any) => {
    onFiltersChange({
      ...filters,
      [key]: value || undefined,
    });
  };

  const hasActiveFilters = Object.values(filters).some(v => v !== undefined && v !== '');

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex gap-2 flex-wrap items-center"
    >
      <div className="flex items-center gap-2 text-sm text-gray-600 mr-3" style={{ fontFamily: 'Roboto, sans-serif' }}>
        <Filter className="w-4 h-4" />
        <span className="font-medium">Filters:</span>
      </div>
      
      <motion.select
        whileHover={{ scale: 1.02 }}
        whileFocus={{ scale: 1.02 }}
        value={filters.tier || ''}
        onChange={(e) => updateFilter('tier', e.target.value)}
        className="px-4 py-2.5 border-2 border-gray-200 rounded-xl text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none transition-all bg-white/80 backdrop-blur-sm shadow-sm hover:shadow-md"
        style={{ fontFamily: 'Roboto, sans-serif' }}
      >
        <option value="">All Tiers</option>
        <option value="Platinum">Platinum</option>
        <option value="Gold">Gold</option>
        <option value="Silver">Silver</option>
        <option value="Bronze">Bronze</option>
      </motion.select>

      <motion.input
        whileHover={{ scale: 1.02 }}
        whileFocus={{ scale: 1.02 }}
        type="text"
        value={filters.state || ''}
        onChange={(e) => updateFilter('state', e.target.value)}
        placeholder="State"
        className="px-4 py-2.5 border-2 border-gray-200 rounded-xl text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none w-28 transition-all bg-white/80 backdrop-blur-sm shadow-sm hover:shadow-md"
        style={{ fontFamily: 'Roboto, sans-serif' }}
      />

      <motion.input
        whileHover={{ scale: 1.02 }}
        whileFocus={{ scale: 1.02 }}
        type="text"
        value={filters.city || ''}
        onChange={(e) => updateFilter('city', e.target.value)}
        placeholder="City"
        className="px-4 py-2.5 border-2 border-gray-200 rounded-xl text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none w-36 transition-all bg-white/80 backdrop-blur-sm shadow-sm hover:shadow-md"
        style={{ fontFamily: 'Roboto, sans-serif' }}
      />

      <motion.input
        whileHover={{ scale: 1.02 }}
        whileFocus={{ scale: 1.02 }}
        type="number"
        value={filters.min_score || ''}
        onChange={(e) => updateFilter('min_score', e.target.value ? parseFloat(e.target.value) : undefined)}
        placeholder="Min Score"
        min="0"
        max="100"
        className="px-4 py-2.5 border-2 border-gray-200 rounded-xl text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none w-28 transition-all bg-white/80 backdrop-blur-sm shadow-sm hover:shadow-md"
        style={{ fontFamily: 'Roboto, sans-serif' }}
      />

      <motion.input
        whileHover={{ scale: 1.02 }}
        whileFocus={{ scale: 1.02 }}
        type="number"
        value={filters.max_score || ''}
        onChange={(e) => updateFilter('max_score', e.target.value ? parseFloat(e.target.value) : undefined)}
        placeholder="Max Score"
        min="0"
        max="100"
        className="px-4 py-2.5 border-2 border-gray-200 rounded-xl text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none w-28 transition-all bg-white/80 backdrop-blur-sm shadow-sm hover:shadow-md"
        style={{ fontFamily: 'Roboto, sans-serif' }}
      />

      {hasActiveFilters && (
        <motion.button
          initial={{ opacity: 0, scale: 0 }}
          animate={{ opacity: 1, scale: 1 }}
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          onClick={() => onFiltersChange({})}
          className="px-4 py-2.5 bg-red-500 text-white rounded-xl text-sm font-medium shadow-md hover:shadow-lg transition-all hover:bg-red-600"
          style={{ fontFamily: 'Roboto, sans-serif' }}
        >
          Clear
        </motion.button>
      )}
    </motion.div>
  );
};

