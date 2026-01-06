#!/usr/bin/env python3
"""
Generate Evaluation Scores and AI Insights (Non-Interactive)
============================================================
This script will:
1. Generate evaluation scores for all contractors
2. Generate AI insights for all contractors
"""

import os
import sys
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

load_dotenv()

def main():
    print("\n" + "="*70)
    print(" GENERATING EVALUATION SCORES AND AI INSIGHTS")
    print("="*70 + "\n")
    
    # Verify tables exist
    print("Verifying tables exist...")
    from supabase import create_client
    supabase = create_client(os.getenv('SUPABASE_URL'), os.getenv('SUPABASE_KEY'))
    
    try:
        supabase.table('ai_insights').select('id').limit(1).execute()
        supabase.table('contractor_evaluation_scores').select('id').limit(1).execute()
        print("✓ Tables verified!")
    except Exception as e:
        print(f"❌ Tables not found: {e}")
        print("\nPlease ensure you've run the SQL in Supabase SQL Editor first.")
        print("The SQL is in: ai_insights_schema.sql")
        return
    
    # Generate scores
    print("\n" + "="*70)
    print(" STEP 1: GENERATING EVALUATION SCORES")
    print("="*70 + "\n")
    
    from src.ai.insights_generator import InsightsGenerator
    generator = InsightsGenerator()
    
    try:
        stats = generator.recalculate_evaluation_scores()
        print(f"\n✓ Evaluation scores generated successfully!")
        print(f"  Processed: {stats.get('processed', 0)}")
        print(f"  Successful: {stats.get('successful', 0)}")
        print(f"  Failed: {stats.get('failed', 0)}")
    except Exception as e:
        print(f"\n❌ Error generating scores: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Generate insights
    print("\n" + "="*70)
    print(" STEP 2: GENERATING AI INSIGHTS")
    print("="*70)
    print("\nThis will take a while (calling Perplexity API for each contractor)...")
    print("Processing in batches with delays to respect API limits.\n")
    
    try:
        stats = generator.generate_all_contractor_insights(batch_size=5, delay=3.0)
        print(f"\n✓ AI insights generated successfully!")
        print(f"  Processed: {stats.get('processed', 0)}")
        print(f"  Successful: {stats.get('successful', 0)}")
        print(f"  Failed: {stats.get('failed', 0)}")
    except Exception as e:
        print(f"\n❌ Error generating insights: {e}")
        import traceback
        traceback.print_exc()
        return
    
    print("\n" + "="*70)
    print(" ✓ COMPLETE!")
    print("="*70)
    print("\nAll evaluation scores and AI insights have been generated.")
    print("Refresh your dashboard at http://localhost:5173 to see them!")

if __name__ == '__main__':
    main()

