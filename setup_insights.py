#!/usr/bin/env python3
"""
Setup and Generate Insights Script
==================================
Creates tables and generates evaluation scores and AI insights for all contractors.
"""

import os
import sys
from dotenv import load_dotenv
from supabase import create_client

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

load_dotenv()

def create_tables():
    """Create AI insights tables in Supabase."""
    print("\n" + "="*60)
    print(" CREATING AI INSIGHTS TABLES")
    print("="*60 + "\n")
    
    supabase = create_client(os.getenv('SUPABASE_URL'), os.getenv('SUPABASE_KEY'))
    
    # Read SQL from file
    sql_file = os.path.join(os.path.dirname(__file__), 'ai_insights_schema.sql')
    
    if not os.path.exists(sql_file):
        print(f"❌ SQL file not found: {sql_file}")
        print("\nPlease run the SQL in ai_insights_schema.sql manually in Supabase SQL Editor")
        return False
    
    with open(sql_file, 'r') as f:
        sql = f.read()
    
    # Split SQL into individual statements
    statements = [s.strip() + ';' for s in sql.split(';') if s.strip() and not s.strip().startswith('--')]
    
    print("⚠️  Cannot execute SQL directly via Supabase Python client.")
    print("Please run the following SQL in Supabase SQL Editor:\n")
    print("="*60)
    print(sql)
    print("="*60)
    print("\nAfter running the SQL, press Enter to continue...")
    input()
    
    # Verify tables exist
    try:
        supabase.table('ai_insights').select('id').limit(1).execute()
        supabase.table('contractor_evaluation_scores').select('id').limit(1).execute()
        print("✓ Tables verified!")
        return True
    except Exception as e:
        print(f"❌ Tables not found: {e}")
        print("Please ensure you've run the SQL in Supabase SQL Editor")
        return False


def generate_scores_and_insights():
    """Generate evaluation scores and AI insights."""
    from src.ai.insights_generator import InsightsGenerator
    
    print("\n" + "="*60)
    print(" GENERATING EVALUATION SCORES AND INSIGHTS")
    print("="*60 + "\n")
    
    generator = InsightsGenerator()
    
    # Step 1: Recalculate evaluation scores
    print("Step 1: Calculating evaluation scores...")
    try:
        score_stats = generator.recalculate_evaluation_scores()
        print(f"✓ Evaluation scores calculated: {score_stats}")
    except Exception as e:
        print(f"❌ Error calculating scores: {e}")
        return False
    
    # Step 2: Generate AI insights
    print("\nStep 2: Generating AI insights (this may take a while)...")
    try:
        insights_stats = generator.generate_all_contractor_insights(batch_size=5, delay=3.0)
        print(f"✓ AI insights generated: {insights_stats}")
    except Exception as e:
        print(f"❌ Error generating insights: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


if __name__ == '__main__':
    print("\n" + "="*60)
    print(" SALES INTELLIGENCE - INSIGHTS SETUP")
    print("="*60)
    
    # Step 1: Create tables
    if not create_tables():
        print("\n❌ Failed to create tables. Please run the SQL manually.")
        sys.exit(1)
    
    # Step 2: Generate scores and insights
    if generate_scores_and_insights():
        print("\n" + "="*60)
        print(" ✓ SETUP COMPLETE!")
        print("="*60)
        print("\nAll evaluation scores and AI insights have been generated.")
        print("You can now view them in the dashboard at http://localhost:5173")
    else:
        print("\n❌ Setup incomplete. Please check errors above.")
        sys.exit(1)

