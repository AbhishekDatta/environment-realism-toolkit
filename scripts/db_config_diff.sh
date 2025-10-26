#!/bin/bash
#
# Example Database Configuration Diff Tool
#
# Compares critical database settings between staging and production
# to identify configuration gaps that could invalidate chaos test results.
# 
# Caution: This tool is NOT PRODUCTION READY - for illustration only.
#
# Usage:
#   ./db_config_diff.sh --prod-host prod-db.example.com --staging-host staging-db.example.com
#

set -e

# Color codes for output
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
NC='\033[0m' # No Color

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --prod-host)
            PROD_HOST="$2"
            shift 2
            ;;
        --staging-host)
            STAGING_HOST="$2"
            shift 2
            ;;
        --db-name)
            DB_NAME="$2"
            shift 2
            ;;
        --user)
            DB_USER="$2"
            shift 2
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Validate required arguments
if [ -z "$PROD_HOST" ] || [ -z "$STAGING_HOST" ]; then
    echo "Usage: $0 --prod-host <host> --staging-host <host> [--db-name <name>] [--user <user>]"
    exit 1
fi

DB_NAME=${DB_NAME:-"postgres"}
DB_USER=${DB_USER:-"postgres"}

echo "=========================================="
echo "DATABASE CONFIGURATION GAP ANALYSIS"
echo "=========================================="
echo "Production:  $PROD_HOST"
echo "Staging:     $STAGING_HOST"
echo "Database:    $DB_NAME"
echo "=========================================="
echo ""

# Function to get config value from database
get_config() {
    local host=$1
    local setting=$2
    psql -h "$host" -U "$DB_USER" -d "$DB_NAME" -t -c "SHOW $setting;" 2>/dev/null | xargs
}

# Function to compare and report config differences
compare_config() {
    local setting=$1
    local description=$2
    
    prod_value=$(get_config "$PROD_HOST" "$setting")
    staging_value=$(get_config "$STAGING_HOST" "$setting")
    
    if [ "$prod_value" != "$staging_value" ]; then
        echo -e "${YELLOW}[GAP FOUND]${NC} $description"
        echo "  Setting:     $setting"
        echo "  Production:  $prod_value"
        echo "  Staging:     $staging_value"
        echo ""
        return 1
    else
        echo -e "${GREEN}[OK]${NC} $description"
        return 0
    fi
}

# Check connection pool settings
echo "Checking Connection Pool Settings..."
echo "----------------------------------------"
compare_config "max_connections" "Maximum Connections"
compare_config "shared_buffers" "Shared Buffers"
echo ""

# Check timeout settings
echo "Checking Timeout Settings..."
echo "----------------------------------------"
compare_config "statement_timeout" "Statement Timeout"
compare_config "idle_in_transaction_session_timeout" "Idle Transaction Timeout"
compare_config "lock_timeout" "Lock Timeout"
echo ""

# Check work memory settings
echo "Checking Memory Settings..."
echo "----------------------------------------"
compare_config "work_mem" "Work Memory"
compare_config "maintenance_work_mem" "Maintenance Work Memory"
compare_config "effective_cache_size" "Effective Cache Size"
echo ""

# Check autovacuum settings
echo "Checking Autovacuum Settings..."
echo "----------------------------------------"
compare_config "autovacuum" "Autovacuum Enabled"
compare_config "autovacuum_max_workers" "Autovacuum Workers"
compare_config "autovacuum_naptime" "Autovacuum Nap Time"
echo ""

# Check WAL settings
echo "Checking WAL Settings..."
echo "----------------------------------------"
compare_config "wal_level" "WAL Level"
compare_config "checkpoint_timeout" "Checkpoint Timeout"
compare_config "max_wal_size" "Max WAL Size"
echo ""

# Get table sizes for comparison
echo "Checking Data Volume..."
echo "----------------------------------------"

prod_tables=$(psql -h "$PROD_HOST" -U "$DB_USER" -d "$DB_NAME" -t -c "
    SELECT 
        schemaname || '.' || tablename as table_name,
        pg_total_relation_size(schemaname||'.'||tablename) as size,
        n_live_tup as row_count
    FROM pg_tables t
    JOIN pg_stat_user_tables s ON t.tablename = s.relname
    WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
    ORDER BY size DESC
    LIMIT 10;
" 2>/dev/null)

staging_tables=$(psql -h "$STAGING_HOST" -U "$DB_USER" -d "$DB_NAME" -t -c "
    SELECT 
        schemaname || '.' || tablename as table_name,
        pg_total_relation_size(schemaname||'.'||tablename) as size,
        n_live_tup as row_count
    FROM pg_tables t
    JOIN pg_stat_user_tables s ON t.tablename = s.relname
    WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
    ORDER BY size DESC
    LIMIT 10;
" 2>/dev/null)

echo "Top 10 Tables by Size:"
echo ""
echo "Production:"
echo "$prod_tables"
echo ""
echo "Staging:"
echo "$staging_tables"
echo ""

# Summary
echo "=========================================="
echo "SUMMARY AND RECOMMENDATIONS"
echo "=========================================="
echo ""
echo "Configuration gaps found above could cause:"
echo "  - Different timeout behavior under load"
echo "  - Different connection pool exhaustion points"
echo "  - Different query performance characteristics"
echo "  - Different autovacuum interference patterns"
echo ""
echo "Recommended actions:"
echo "  1. Match critical timeout settings (statement_timeout)"
echo "  2. Document connection pool differences"
echo "  3. Verify table sizes for queries under test"
echo "  4. Consider testing during autovacuum windows"
echo ""
echo "For full audit template, see:"
echo "  templates/environment-audit-template.md"
echo "=========================================="
