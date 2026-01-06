# Supabase Setup & Commands

## Quick Start

### 1. Create Database Schema

First, you need to create the tables in your Supabase database. Run this command to get the SQL schema:

```bash
source venv/bin/activate
python -m src.etl.pipeline --schema > schema.sql
```

Then:
1. Go to your Supabase project dashboard
2. Navigate to **SQL Editor**
3. Copy and paste the contents of `schema.sql`
4. Click **Run** to execute

Alternatively, you can view the schema directly:

```bash
python -m src.etl.pipeline --schema
```

### 2. Set Up Environment Variables

Make sure your `.env` file has:

```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-role-key-here
```

**Important:** Use the **Service Role Key** (not the anon key) for ETL operations. You can find it in:
- Supabase Dashboard → Settings → API → `service_role` key

### 3. Run the ETL Pipeline

Once the schema is created, run:

```bash
source venv/bin/activate
python -m src.etl.pipeline --input data/contractors.json
```

## Commands Reference

### Generate Schema SQL
```bash
python -m src.etl.pipeline --schema > schema.sql
```

### Run ETL Pipeline
```bash
python -m src.etl.pipeline --input data/contractors.json
```

### Run with Custom Input File
```bash
python -m src.etl.pipeline --input path/to/your/contractors.json
```

## What Gets Loaded

The pipeline loads data into these tables:

1. **contractors** - Core contractor profiles
2. **certifications** - Certification master list
3. **contractor_certifications** - Many-to-many relationship
4. **contractor_reviews** - Individual reviews with sentiment
5. **sales_priorities** - Lead scores and rankings
6. **sales_recommendations** - Actionable sales items
7. **market_summaries** - Geographic market intelligence

## Useful Supabase Queries

### View Top Leads
```sql
SELECT * FROM v_top_leads LIMIT 20;
```

### View Market Opportunities
```sql
SELECT * FROM v_market_opportunities LIMIT 10;
```

### Get Contractor Details
```sql
SELECT * FROM v_contractor_details WHERE gaf_id = '1001655';
```

### Count by Tier
```sql
SELECT lead_tier, COUNT(*) as count 
FROM sales_priorities 
GROUP BY lead_tier 
ORDER BY count DESC;
```

## Troubleshooting

### Error: "Could not find the table"
- Make sure you've run the schema SQL in Supabase SQL Editor
- Check that you're using the correct project URL and service role key

### Error: "Missing SUPABASE_URL or SUPABASE_KEY"
- Verify your `.env` file has both variables set
- Make sure you're using the service role key, not the anon key

### Data Not Appearing
- Check Supabase logs in the dashboard
- Verify RLS (Row Level Security) policies if you enabled them
- Try querying directly: `SELECT * FROM contractors LIMIT 5;`

