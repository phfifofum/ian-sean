#!/bin/bash

# Bullion Agents - COMPLETE Database Content Deletion Script
# ⚠️  DANGER: DELETES ALL DATABASE CONTENT FROM ALL INDICES ⚠️
# Safely deletes ALL content from ALL databases with verification checks

echo "🗑️  BULLION AGENTS - COMPLETE DATABASE DELETION"
echo "=============================================="
echo "🚨 CRITICAL WARNING: This script DELETES ALL database content!"
echo "   📊 This includes: ALL news articles, regulations, policies"
echo "   🗂️  From ALL indices: bullion_articles, kyc_regulations, kyc_knowledge_base"
echo "   🔗 From ALL Neo4j nodes: Articles, Topics, Entities, Regulations, Policies"

# Function to show usage
show_usage() {
    echo ""
    echo "📖 USAGE:"
    echo "   ./scripts/delete_database_content.sh elasticsearch    # Delete ALL Elasticsearch data (news + compliance)"
    echo "   ./scripts/delete_database_content.sh neo4j           # Delete ALL Neo4j data (news + compliance)"  
    echo "   ./scripts/delete_database_content.sh all             # Delete ALL database data (EVERYTHING)"
    echo ""
    echo "🔍 SAFETY CHECKS:"
    echo "   - Verifies databases are running before deletion"
    echo "   - Confirms deletion with curl verification"
    echo "   - Only completes if databases are confirmed empty"
    echo ""
    exit 1
}

# Function to check if Elasticsearch is running and has data
check_elasticsearch() {
    echo "🔍 Checking Elasticsearch status..."
    
    # Check if Elasticsearch is running
    if ! curl -s "http://localhost:9200/_cluster/health" > /dev/null 2>&1; then
        echo "❌ Elasticsearch is not running on localhost:9200"
        return 1
    fi
    
    # Get index information
    local indices_response=$(curl -s "http://localhost:9200/_cat/indices?format=json" 2>/dev/null)
    
    if [ $? -ne 0 ] || [ -z "$indices_response" ] || [ "$indices_response" = "[]" ]; then
        echo "✅ Elasticsearch is running but has no indices (already empty)"
        return 2
    fi
    
    echo "📊 Current Elasticsearch indices:"
    echo "$indices_response" | jq -r '.[] | "   - \(.index): \(.["docs.count"]) documents"' 2>/dev/null || echo "$indices_response"
    return 0
}

# Function to check if Neo4j is running and has data
check_neo4j() {
    echo "🔍 Checking Neo4j status..."
    
    # Check if Neo4j is running (try both auth and no-auth)
    local neo4j_status=""
    if curl -s "http://localhost:7474/db/data/" > /dev/null 2>&1; then
        neo4j_status="running"
    elif curl -s -u "neo4j:password" "http://localhost:7474/db/data/" > /dev/null 2>&1; then
        neo4j_status="running_auth"
    else
        echo "❌ Neo4j is not running on localhost:7474"
        return 1
    fi
    
    # Try to get node count (simple query)
    local node_count_query='{"statements":[{"statement":"MATCH (n) RETURN count(n) as count"}]}'
    local node_response=""
    
    if [ "$neo4j_status" = "running_auth" ]; then
        node_response=$(curl -s -u "neo4j:password" -H "Content-Type: application/json" -X POST -d "$node_count_query" "http://localhost:7474/db/data/transaction/commit" 2>/dev/null)
    else
        node_response=$(curl -s -H "Content-Type: application/json" -X POST -d "$node_count_query" "http://localhost:7474/db/data/transaction/commit" 2>/dev/null)
    fi
    
    if [ $? -ne 0 ] || [ -z "$node_response" ]; then
        echo "⚠️  Neo4j is running but query failed (may be empty or auth required)"
        return 2
    fi
    
    # Extract count from response
    local node_count=$(echo "$node_response" | jq -r '.results[0].data[0].row[0]' 2>/dev/null || echo "unknown")
    
    if [ "$node_count" = "0" ]; then
        echo "✅ Neo4j is running but has no nodes (already empty)"
        return 2
    elif [ "$node_count" != "unknown" ]; then
        echo "📊 Current Neo4j data: $node_count nodes"
        return 0
    else
        echo "⚠️  Neo4j status unclear, proceeding with caution"
        return 0
    fi
}

# Function to delete Elasticsearch data
delete_elasticsearch() {
    echo ""
    echo "🗑️  DELETING ELASTICSEARCH DATA..."
    echo "================================="
    
    check_elasticsearch
    local es_status=$?
    
    if [ $es_status -eq 1 ]; then
        echo "❌ Cannot delete - Elasticsearch not running"
        return 1
    elif [ $es_status -eq 2 ]; then
        echo "✅ Elasticsearch already empty, nothing to delete"
        return 0
    fi
    
    # Confirm deletion
    echo ""
    echo "🚨 CRITICAL: About to DELETE ALL Elasticsearch data!"
    echo "   📊 This includes: ALL news articles, regulations, policies"
    echo "   🗂️  From ALL indices: bullion_articles, kyc_regulations, kyc_knowledge_base"
    echo "🔄 Press ENTER to continue or Ctrl+C to cancel..."
    read -r
    
    # Delete all indices
    echo "🗑️  Deleting all Elasticsearch indices..."
    curl -s -X DELETE "http://localhost:9200/_all" > /dev/null
    
    # Wait a moment for deletion to process
    sleep 2
    
    # Verify deletion
    echo "🔍 Verifying Elasticsearch is empty..."
    check_elasticsearch
    local verify_status=$?
    
    if [ $verify_status -eq 2 ]; then
        echo "✅ Elasticsearch data deletion confirmed!"
        return 0
    else
        echo "❌ Elasticsearch deletion verification failed!"
        return 1
    fi
}

# Function to delete Neo4j data
delete_neo4j() {
    echo ""
    echo "🗑️  DELETING NEO4J DATA..."
    echo "========================"
    
    check_neo4j
    local neo4j_status=$?
    
    if [ $neo4j_status -eq 1 ]; then
        echo "❌ Cannot delete - Neo4j not running"
        return 1
    elif [ $neo4j_status -eq 2 ]; then
        echo "✅ Neo4j already empty, nothing to delete"
        return 0
    fi
    
    # Confirm deletion
    echo ""
    echo "🚨 CRITICAL: About to DELETE ALL Neo4j data!"
    echo "   🔗 This includes: ALL Articles, Topics, Entities, Regulations, Policies"
    echo "   📊 ALL relationships and graph connections will be destroyed"
    echo "🔄 Press ENTER to continue or Ctrl+C to cancel..."
    read -r
    
    # Delete all nodes and relationships
    echo "🗑️  Deleting all Neo4j nodes and relationships..."
    local delete_query='{"statements":[{"statement":"MATCH (n) DETACH DELETE n"}]}'
    
    # Try with and without auth
    if curl -s -u "neo4j:password" -H "Content-Type: application/json" -X POST -d "$delete_query" "http://localhost:7474/db/data/transaction/commit" > /dev/null 2>&1; then
        echo "   Used authenticated connection"
    elif curl -s -H "Content-Type: application/json" -X POST -d "$delete_query" "http://localhost:7474/db/data/transaction/commit" > /dev/null 2>&1; then
        echo "   Used non-authenticated connection"
    else
        echo "❌ Failed to execute Neo4j deletion query"
        return 1
    fi
    
    # Wait a moment for deletion to process
    sleep 2
    
    # Verify deletion
    echo "🔍 Verifying Neo4j is empty..."
    check_neo4j
    local verify_status=$?
    
    if [ $verify_status -eq 2 ]; then
        echo "✅ Neo4j data deletion confirmed!"
        return 0
    else
        echo "❌ Neo4j deletion verification failed!"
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
cd "$(dirname "$0")/.."
PROJECT_ROOT=$(pwd)
echo "📂 Project root: $PROJECT_ROOT"

case "$DATABASE_TARGET" in
    "elasticsearch" | "elastic" | "es")
        echo "🎯 Target: Elasticsearch database"
        delete_elasticsearch
        exit_code=$?
        ;;
    "neo4j" | "neo" | "graph")
        echo "🎯 Target: Neo4j database"
        delete_neo4j
        exit_code=$?
        ;;
    "all" | "both")
        echo "🎯 Target: ALL databases (Elasticsearch + Neo4j)"
        echo ""
        delete_elasticsearch
        es_result=$?
        delete_neo4j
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
    echo "🎉 DATABASE DELETION COMPLETED SUCCESSFULLY!"
    echo "==========================================="
    echo "✅ All requested databases have been verified empty"
else
    echo "❌ DATABASE DELETION FAILED!"
    echo "==========================="
    echo "⚠️  Some databases may not be empty - check manually"
fi

echo ""
echo "🔍 VERIFICATION COMMANDS:"
echo "   curl http://localhost:9200/_cat/indices     # Check Elasticsearch"
echo "   # Neo4j: Visit http://localhost:7474 and run: MATCH (n) RETURN count(n)"
echo ""
echo "🚀 TO RESTART SERVICES:"
echo "   ./scripts/restart_all_services.sh                   # Apps only"
echo "   ./scripts/restart_all_services_and_docker.sh        # Full system"

exit $exit_code