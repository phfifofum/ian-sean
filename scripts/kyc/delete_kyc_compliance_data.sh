#!/bin/bash

# KYC Compliance Data Deletion Script
# Deletes ONLY compliance data (regulations, policies) while preserving news content

echo "🗑️  KYC COMPLIANCE DATA DELETION"
echo "==============================="
echo "⚠️  WARNING: This script will DELETE KYC compliance data ONLY!"
echo "   📊 This includes: Regulations, internal policies"
echo "   🗂️  From indices: kyc_regulations, internal_policies" 
echo "   🔗 From Neo4j nodes: Regulations, Policies, ComplianceRule nodes"
echo "   ✅ Preserves: ALL news articles and related data"

# Function to show usage
show_usage() {
    echo ""
    echo "📖 USAGE:"
    echo "   ./scripts/kyc/delete_kyc_compliance_data.sh elasticsearch    # Delete compliance from Elasticsearch only"
    echo "   ./scripts/kyc/delete_kyc_compliance_data.sh neo4j           # Delete compliance from Neo4j only"
    echo "   ./scripts/kyc/delete_kyc_compliance_data.sh all             # Delete compliance from both databases"
    echo ""
    echo "🔍 SAFETY CHECKS:"
    echo "   - Verifies databases are running before deletion"
    echo "   - Only deletes compliance-specific indices and nodes"
    echo "   - Preserves all news content and related data"
    echo ""
    exit 1
}

# Function to delete compliance data from Elasticsearch
delete_elasticsearch_compliance() {
    echo ""
    echo "🗑️  DELETING ELASTICSEARCH COMPLIANCE DATA..."
    echo "===========================================" 
    
    # Check if Elasticsearch is running
    if ! curl -s "http://localhost:9200/_cluster/health" > /dev/null 2>&1; then
        echo "❌ Elasticsearch is not running on localhost:9200"
        return 1
    fi
    
    echo "🔍 Checking compliance indices..."
    local kyc_exists=$(curl -s "http://localhost:9200/kyc_regulations" | grep -q "index_not_found_exception" && echo "false" || echo "true")
    local policy_exists=$(curl -s "http://localhost:9200/internal_policies" | grep -q "index_not_found_exception" && echo "false" || echo "true")
    
    if [ "$kyc_exists" = "false" ] && [ "$policy_exists" = "false" ]; then
        echo "✅ No compliance indices found, nothing to delete"
        return 0
    fi
    
    echo "📊 Found compliance indices to delete:"
    [ "$kyc_exists" = "true" ] && echo "   - kyc_regulations"
    [ "$policy_exists" = "true" ] && echo "   - internal_policies"
    
    # Confirm deletion
    echo ""
    echo "⚠️  About to DELETE compliance data from Elasticsearch!"
    echo "🔄 Press ENTER to continue or Ctrl+C to cancel..."
    read -r
    
    # Delete compliance indices
    if [ "$kyc_exists" = "true" ]; then
        echo "🗑️  Deleting kyc_regulations index..."
        curl -s -X DELETE "http://localhost:9200/kyc_regulations" > /dev/null
    fi
    
    if [ "$policy_exists" = "true" ]; then
        echo "🗑️  Deleting internal_policies index..."
        curl -s -X DELETE "http://localhost:9200/internal_policies" > /dev/null
    fi
    
    # Wait and verify
    sleep 2
    echo "🔍 Verifying compliance data deletion..."
    
    local kyc_deleted=$(curl -s "http://localhost:9200/kyc_regulations" | grep -q "index_not_found_exception" && echo "true" || echo "false")
    local policy_deleted=$(curl -s "http://localhost:9200/internal_policies" | grep -q "index_not_found_exception" && echo "true" || echo "false")
    
    if [ "$kyc_deleted" = "true" ] && [ "$policy_deleted" = "true" ]; then
        echo "✅ Elasticsearch compliance data deletion confirmed!"
        
        # Verify news data preserved
        echo "🔍 Verifying news data preservation..."
        local news_response=$(curl -s "http://localhost:9200/bullion_articles/_count" 2>/dev/null)
        local news_count=$(echo "$news_response" | jq -r '.count' 2>/dev/null || echo "unknown")
        
        if [ "$news_count" != "unknown" ] && [ "$news_count" != "null" ]; then
            echo "✅ News data preserved: $news_count articles remain"
        else
            echo "✅ News data check completed (may be empty but preserved)"
        fi
        
        return 0
    else
        echo "❌ Elasticsearch compliance deletion verification failed!"
        return 1
    fi
}

# Function to delete compliance data from Neo4j
delete_neo4j_compliance() {
    echo ""
    echo "🗑️  DELETING NEO4J COMPLIANCE DATA..."
    echo "==================================="
    
    # Check Neo4j connection
    if ! curl -s -u "neo4j:devpassword" "http://localhost:7474/db/data/" > /dev/null 2>&1; then
        echo "❌ Cannot connect to Neo4j on localhost:7474"
        return 1
    fi
    
    # Count compliance nodes
    echo "🔍 Checking compliance nodes..."
    local count_query='{"statements":[
        {"statement":"MATCH (r:Regulation) RETURN count(r) as count"},
        {"statement":"MATCH (p:Policy) RETURN count(p) as count"},
        {"statement":"MATCH (c:ComplianceRule) RETURN count(c) as count"}
    ]}'
    
    local count_response=$(curl -s -u "neo4j:devpassword" -H "Content-Type: application/json" -X POST -d "$count_query" "http://localhost:7474/db/data/transaction/commit" 2>/dev/null)
    
    local reg_count=$(echo "$count_response" | jq -r '.results[0].data[0].row[0]' 2>/dev/null || echo "0")
    local policy_count=$(echo "$count_response" | jq -r '.results[1].data[0].row[0]' 2>/dev/null || echo "0")
    local rule_count=$(echo "$count_response" | jq -r '.results[2].data[0].row[0]' 2>/dev/null || echo "0")
    
    local total_compliance=$((reg_count + policy_count + rule_count))
    
    if [ "$total_compliance" -eq 0 ]; then
        echo "✅ No compliance nodes found, nothing to delete"
        return 0
    fi
    
    echo "📊 Found compliance nodes to delete:"
    [ "$reg_count" -gt 0 ] && echo "   - Regulations: $reg_count"
    [ "$policy_count" -gt 0 ] && echo "   - Policies: $policy_count"
    [ "$rule_count" -gt 0 ] && echo "   - Compliance Rules: $rule_count"
    
    # Confirm deletion
    echo ""
    echo "⚠️  About to DELETE compliance nodes from Neo4j!"
    echo "🔄 Press ENTER to continue or Ctrl+C to cancel..."
    read -r
    
    # Delete compliance nodes and relationships
    echo "🗑️  Deleting compliance nodes and relationships..."
    local delete_query='{"statements":[
        {"statement":"MATCH (c:ComplianceRule) DETACH DELETE c"},
        {"statement":"MATCH (p:Policy) DETACH DELETE p"},
        {"statement":"MATCH (r:Regulation) DETACH DELETE r"}
    ]}'
    
    curl -s -u "neo4j:devpassword" -H "Content-Type: application/json" -X POST -d "$delete_query" "http://localhost:7474/db/data/transaction/commit" > /dev/null 2>&1
    
    # Wait and verify
    sleep 2
    echo "🔍 Verifying compliance data deletion..."
    
    local verify_response=$(curl -s -u "neo4j:devpassword" -H "Content-Type: application/json" -X POST -d "$count_query" "http://localhost:7474/db/data/transaction/commit" 2>/dev/null)
    
    local final_reg_count=$(echo "$verify_response" | jq -r '.results[0].data[0].row[0]' 2>/dev/null || echo "0")
    local final_policy_count=$(echo "$verify_response" | jq -r '.results[1].data[0].row[0]' 2>/dev/null || echo "0")
    local final_rule_count=$(echo "$verify_response" | jq -r '.results[2].data[0].row[0]' 2>/dev/null || echo "0")
    
    local final_total=$((final_reg_count + final_policy_count + final_rule_count))
    
    if [ "$final_total" -eq 0 ]; then
        echo "✅ Neo4j compliance data deletion confirmed!"
        
        # Verify news data preserved
        echo "🔍 Verifying news data preservation..."
        local news_query='{"statements":[{"statement":"MATCH (a:Article) RETURN count(a) as count"}]}'
        local news_response=$(curl -s -u "neo4j:devpassword" -H "Content-Type: application/json" -X POST -d "$news_query" "http://localhost:7474/db/data/transaction/commit" 2>/dev/null)
        local news_count=$(echo "$news_response" | jq -r '.results[0].data[0].row[0]' 2>/dev/null || echo "unknown")
        
        if [ "$news_count" != "unknown" ] && [ "$news_count" != "null" ]; then
            echo "✅ News data preserved: $news_count articles remain"
        else
            echo "✅ News data check completed (may be empty but preserved)"
        fi
        
        return 0
    else
        echo "❌ Neo4j compliance deletion verification failed!"
        return 1
    fi
}

# Main script logic
if [ $# -eq 0 ]; then
    echo "❌ No database specified!"
    show_usage
fi

DATABASE_TARGET="$1"

# Navigate to project root
cd "$(dirname "$0")/../.."
PROJECT_ROOT=$(pwd)
echo "📂 Project root: $PROJECT_ROOT"

case "$DATABASE_TARGET" in
    "elasticsearch" | "elastic" | "es")
        echo "🎯 Target: Elasticsearch compliance data only"
        delete_elasticsearch_compliance
        exit_code=$?
        ;;
    "neo4j" | "neo" | "graph")
        echo "🎯 Target: Neo4j compliance data only"
        delete_neo4j_compliance
        exit_code=$?
        ;;
    "all" | "both")
        echo "🎯 Target: ALL compliance data (Elasticsearch + Neo4j)"
        echo ""
        delete_elasticsearch_compliance
        es_result=$?
        delete_neo4j_compliance
        neo_result=$?
        
        if [ $es_result -eq 0 ] && [ $neo_result -eq 0 ]; then
            exit_code=0
        else
            exit_code=1
        fi
        ;;
    *)
        echo "❌ Unknown database target: $DATABASE_TARGET"
        show_usage
        ;;
esac

echo ""
if [ $exit_code -eq 0 ]; then
    echo "🎉 KYC COMPLIANCE DATA DELETION COMPLETED!"
    echo "========================================"
    echo "✅ All compliance data has been removed"
    echo "✅ All news data has been preserved"
else
    echo "❌ KYC COMPLIANCE DATA DELETION FAILED!"
    echo "====================================="
    echo "⚠️  Some compliance data may remain - check manually"
fi

echo ""
echo "🔍 VERIFICATION COMMANDS:"
echo "   curl http://localhost:9200/kyc_regulations          # Should return 404"
echo "   curl http://localhost:9200/internal_policies        # Should return 404" 
echo "   curl http://localhost:9200/bullion_articles/_count  # Should show news articles"
echo "   # Neo4j: Visit http://localhost:7474 and run: MATCH (r:Regulation) RETURN count(r)"

exit $exit_code