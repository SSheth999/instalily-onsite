/**
 * Evaluation Score Component
 */

import { motion } from 'framer-motion';
import { Progress } from './Progress';
import type { EvaluationScore as EvaluationScoreType } from '../types';

interface EvaluationScoreProps {
  evaluation: EvaluationScoreType;
}

export const EvaluationScore = ({ evaluation }: EvaluationScoreProps) => {
  const getScoreColor = (score: number) => {
    if (score >= 90) return 'text-green-600';
    if (score >= 80) return 'text-blue-600';
    if (score >= 70) return 'text-yellow-600';
    if (score >= 60) return 'text-orange-600';
    return 'text-red-600';
  };

  const getCategoryColor = (category: string) => {
    switch (category) {
      case 'Exceptional': return 'bg-green-100 text-green-800 border-green-300';
      case 'Excellent': return 'bg-blue-100 text-blue-800 border-blue-300';
      case 'Good': return 'bg-yellow-100 text-yellow-800 border-yellow-300';
      case 'Fair': return 'bg-orange-100 text-orange-800 border-orange-300';
      default: return 'bg-gray-100 text-gray-800 border-gray-300';
    }
  };

  const components = [
    { name: 'Business Health', score: evaluation.business_health_score, weight: 25 },
    { name: 'Market Position', score: evaluation.market_position_score, weight: 20 },
    { name: 'Growth Potential', score: evaluation.growth_potential_score, weight: 20 },
    { name: 'Engagement Ready', score: evaluation.engagement_readiness_score, weight: 15 },
    { name: 'Financial Stability', score: evaluation.financial_stability_score, weight: 10 },
    { name: 'Product Fit', score: evaluation.product_fit_score, weight: 10 },
  ];

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50 rounded-2xl p-7 border-2 border-blue-300/60 shadow-2xl mb-6"
      style={{ fontFamily: 'Roboto, sans-serif', boxShadow: '0 20px 25px -5px rgba(59, 130, 246, 0.2), 0 10px 10px -5px rgba(59, 130, 246, 0.1)' }}
    >
      <div className="flex items-center justify-between mb-6">
        <div>
          <motion.h3
            initial={{ x: -20, opacity: 0 }}
            animate={{ x: 0, opacity: 1 }}
            transition={{ delay: 0.1 }}
            className="text-xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent mb-2"
            style={{ fontFamily: 'Roboto, sans-serif', fontWeight: 700 }}
          >
            Evaluation Score
          </motion.h3>
          <p className="text-sm text-gray-600" style={{ fontFamily: 'Roboto, sans-serif' }}>Comprehensive contractor assessment</p>
        </div>
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ delay: 0.2, type: "spring" }}
          className="text-right"
        >
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{ delay: 0.3, type: "spring" }}
            className={`text-4xl font-bold ${getScoreColor(evaluation.overall_score)}`}
            style={{ fontFamily: 'Roboto, sans-serif', fontWeight: 700 }}
          >
            {evaluation.overall_score.toFixed(1)}
          </motion.div>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.4 }}
            className={`inline-block px-4 py-1.5 rounded-full text-sm font-semibold border-2 mt-2 shadow-sm ${getCategoryColor(evaluation.score_category)}`}
            style={{ fontFamily: 'Roboto, sans-serif' }}
          >
            {evaluation.score_category}
          </motion.div>
        </motion.div>
      </div>

      {/* Component Scores */}
      <div className="space-y-4">
        {components.map((component, index) => (
          <motion.div
            key={component.name}
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.5 + index * 0.1 }}
          >
            <div className="flex justify-between items-center mb-2">
              <span className="text-sm font-semibold text-gray-700" style={{ fontFamily: 'Roboto, sans-serif' }}>
                {component.name}
              </span>
              <span className="text-sm font-bold text-gray-900" style={{ fontFamily: 'Roboto, sans-serif' }}>
                {component.score.toFixed(1)} / 100
                <span className="text-gray-500 ml-1 font-normal">({component.weight}%)</span>
              </span>
            </div>
            <Progress value={component.score} max={100} />
          </motion.div>
        ))}
      </div>

      {/* Rationale */}
      {evaluation.rationale && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6 }}
          className="mt-6 p-5 bg-white/80 backdrop-blur-sm rounded-lg border border-gray-200/50 shadow-sm"
        >
          <h4 className="font-semibold text-gray-900 mb-3 text-base" style={{ fontFamily: 'Roboto, sans-serif', fontWeight: 600 }}>
            Score Rationale
          </h4>
          <p className="text-sm text-gray-700 leading-relaxed" style={{ fontFamily: 'Roboto, sans-serif' }}>{evaluation.rationale}</p>
        </motion.div>
      )}
    </motion.div>
  );
};

