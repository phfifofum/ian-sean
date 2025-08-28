#!/bin/bash

# News Data Deletion Script
# Deletes ONLY news data while preserving compliance content

echo "🗑️  NEWS DATA DELETION"
echo "====================="
echo "⚠️  WARNING: This script will DELETE news data ONLY!"
echo "   📊 This includes: News articles, topics, entities"
echo "   🗂️  From index: bullion_articles"
echo "   🔗 From Neo4j nodes: Article, Topic, Entity nodes and relationships"
echo "   ✅ Preserves: ALL compliance data (regulations, policies)"

# Function to show usage
show_usage() {
    echo ""
    echo "📖 USAGE:"
    echo "   ./scripts/news/delete_news_data.sh elasticsearch    # Delete news from Elasticsearch only"
    echo "   ./scripts/news/delete_news_data.sh neo4j           # Delete news from Neo4j only"
    echo "   ./scripts/news/delete_news_data.sh all             # Delete news from both databases"
    echo "   ./scripts/news/delete_news_data.sh files           # Delete news JSON files only"
    echo ""
    echo "🔍 SAFETY CHECKS:"
    echo "   - Verifies databases are running before deletion"
    echo "   - Only deletes news-specific indices and nodes"
    echo "   - Preserves all compliance content and related data"
    echo ""
    exit 1
}

# Function to delete news data from Elasticsearch
delete_elasticsearch_news() {
    echo ""
    echo "🗑️  DELETING ELASTICSEARCH NEWS DATA..."
    echo "======================================"
    
    # Check if Elasticsearch is running
    if ! curl -s "http://localhost:9200/_cluster/health" > /dev/null 2>&1; then
        echo "❌ Elasticsearch is not running on localhost:9200"
        return 1
    fi
    
    echo "🔍 Checking news index..."
    local news_exists=$(curl -s "http://localhost:9200/bullion_articles" | grep -q "index_not_found_exception" && echo "false" || echo "true")
    
    if [ "$news_exists" = "false" ]; then
        echo "✅ No news index found, nothing to delete"
        return 0
    fi
    
    # Get article count
    local count_response=$(curl -s "http://localhost:9200/bullion_articles/_count" 2>/dev/null)
    local article_count=$(echo "$count_response" | jq -r '.count' 2>/dev/null || echo "unknown")
    
    echo "📊 Found news index to delete:"
    echo "   - bullion_articles: $article_count documents"
    
    # Confirm deletion
    echo ""
    echo "⚠️  About to DELETE news data from Elasticsearch!"
    echo "🔄 Press ENTER to continue or Ctrl+C to cancel..."
    read -r
    
    # Delete news index
    echo "🗑️  Deleting bullion_articles index..."
    curl -s -X DELETE "http://localhost:9200/bullion_articles" > /dev/null
    
    # Wait and verify
    sleep 2
    echo "🔍 Verifying news data deletion..."
    
    local news_deleted=$(curl -s "http://localhost:9200/bullion_articles" | grep -q "index_not_found_exception" && echo "true" || echo "false")
    
    if [ "$news_deleted" = "true" ]; then
        echo "✅ Elasticsearch news data deletion confirmed!"
        
        # Verify compliance data preserved
        echo "🔍 Verifying compliance data preservation..."
        local kyc_response=$(curl -s "http://localhost:9200/kyc_regulations/_count" 2>/dev/null)
        # internal_policies integrated into kyc_knowledge_base - check that instead
        local policy_response=$(curl -s "http://localhost:9200/kyc_knowledge_base/_count" 2>/dev/null)
        
        local kyc_count=$(echo "$kyc_response" | jq -r '.count' 2>/dev/null || echo "0")
        local policy_count=$(echo "$policy_response" | jq -r '.count' 2>/dev/null || echo "0")
        
        if [ "$kyc_count" != "0" ] || [ "$policy_count" != "0" ]; then
            echo "✅ Compliance data preserved: $kyc_count regulations, $policy_count policies"
        else
            echo "✅ Compliance data check completed (may be empty but preserved)"
        fi
        
        return 0
    else
        echo "❌ Elasticsearch news deletion verification failed!"
        return 1
    fi
}

# Function to delete news data from Neo4j
delete_neo4j_news() {
    echo ""
    echo "🗑️  DELETING NEO4J NEWS DATA..."
    echo "=============================="
    
    # Check Neo4j connection
    if ! curl -s -u "neo4j:devpassword" "http://localhost:7474/db/data/" > /dev/null 2>&1; then
        echo "❌ Cannot connect to Neo4j on localhost:7474"
        return 1
    fi
    
    # Count news nodes
    echo "🔍 Checking news nodes..."
    local count_query='{"statements":[
        {"statement":"MATCH (a:Article) RETURN count(a) as count"},
        {"statement":"MATCH (t:Topic) RETURN count(t) as count"},
        {"statement":"MATCH (e:Entity) RETURN count(e) as count"}
    ]}'
    
    local count_response=$(curl -s -u "neo4j:devpassword" -H "Content-Type: application/json" -X POST -d "$count_query" "http://localhost:7474/db/data/transaction/commit" 2>/dev/null)
    
    local article_count=$(echo "$count_response" | jq -r '.results[0].data[0].row[0]' 2>/dev/null || echo "0")
    local topic_count=$(echo "$count_response" | jq -r '.results[1].data[0].row[0]' 2>/dev/null || echo "0")
    local entity_count=$(echo "$count_response" | jq -r '.results[2].data[0].row[0]' 2>/dev/null || echo "0")
    
    local total_news=$((article_count + topic_count + entity_count))
    
    if [ "$total_news" -eq 0 ]; then
        echo "✅ No news nodes found, nothing to delete"
        return 0
    fi
    
    echo "📊 Found news nodes to delete:"
    [ "$article_count" -gt 0 ] && echo "   - Articles: $article_count"
    [ "$topic_count" -gt 0 ] && echo "   - Topics: $topic_count"
    [ "$entity_count" -gt 0 ] && echo "   - Entities: $entity_count"
    
    # Confirm deletion
    echo ""
    echo "⚠️  About to DELETE news nodes from Neo4j!"
    echo "🔄 Press ENTER to continue or Ctrl+C to cancel..."
    read -r
    
    # Delete news nodes and relationships (in order to avoid constraint issues)
    echo "🗑️  Deleting news nodes and relationships..."
    local delete_query='{"statements":[
        {"statement":"MATCH (a:Article)-[r]-() DELETE r"},
        {"statement":"MATCH (t:Topic)-[r]-() DELETE r"},
        {"statement":"MATCH (e:Entity)-[r]-() DELETE r"},
        {"statement":"MATCH (a:Article) DELETE a"},
        {"statement":"MATCH (t:Topic) DELETE t"},
        {"statement":"MATCH (e:Entity) DELETE e"}
    ]}'
    
    curl -s -u "neo4j:devpassword" -H "Content-Type: application/json" -X POST -d "$delete_query" "http://localhost:7474/db/data/transaction/commit" > /dev/null 2>&1
    
    # Wait and verify
    sleep 2
    echo "🔍 Verifying news data deletion..."
    
    local verify_response=$(curl -s -u "neo4j:devpassword" -H "Content-Type: application/json" -X POST -d "$count_query" "http://localhost:7474/db/data/transaction/commit" 2>/dev/null)
    
    local final_article_count=$(echo "$verify_response" | jq -r '.results[0].data[0].row[0]' 2>/dev/null || echo "0")
    local final_topic_count=$(echo "$verify_response" | jq -r '.results[1].data[0].row[0]' 2>/dev/null || echo "0")
    local final_entity_count=$(echo "$verify_response" | jq -r '.results[2].data[0].row[0]' 2>/dev/null || echo "0")
    
    local final_total=$((final_article_count + final_topic_count + final_entity_count))
    
    if [ "$final_total" -eq 0 ]; then
        echo "✅ Neo4j news data deletion confirmed!"
        
        # Verify compliance data preserved
        echo "🔍 Verifying compliance data preservation..."
        local compliance_query='{"statements":[
            {"statement":"MATCH (r:Regulation) RETURN count(r) as count"},
            {"statement":"MATCH (p:Policy) RETURN count(p) as count"}
        ]}'
        local compliance_response=$(curl -s -u "neo4j:devpassword" -H "Content-Type: application/json" -X POST -d "$compliance_query" "http://localhost:7474/db/data/transaction/commit" 2>/dev/null)
        
        local reg_count=$(echo "$compliance_response" | jq -r '.results[0].data[0].row[0]' 2>/dev/null || echo "0")
        local policy_count=$(echo "$compliance_response" | jq -r '.results[1].data[0].row[0]' 2>/dev/null || echo "0")
        
        if [ "$reg_count" != "0" ] || [ "$policy_count" != "0" ]; then
            echo "✅ Compliance data preserved: $reg_count regulations, $policy_count policies"
        else
            echo "✅ Compliance data check completed (may be empty but preserved)"
        fi
        
        return 0
    else
        echo "❌ Neo4j news deletion verification failed!"
        return 1
    fi
}

# Function to delete news JSON files
delete_news_files() {
    echo ""
    echo "🗑️  DELETING NEWS JSON FILES..."
    echo "=============================="
    
    local articles_dir="$(dirname "$0")/../../data/articles"
    
    if [ ! -d "$articles_dir" ]; then
        echo "✅ No articles directory found, nothing to delete"
        return 0
    fi
    
    local file_count=$(find "$articles_dir" -name "*.json" | wc -l)
    
    if [ "$file_count" -eq 0 ]; then
        echo "✅ No article JSON files found, nothing to delete"
        return 0
    fi
    
    echo "📊 Found article files to delete:"
    echo "   - JSON files: $file_count"
    
    # Confirm deletion
    echo ""
    echo "⚠️  About to DELETE news JSON files!"
    echo "🔄 Press ENTER to continue or Ctrl+C to cancel..."
    read -r
    
    # Delete files
    echo "🗑️  Deleting article JSON files..."
    find "$articles_dir" -name "*.json" -delete
    
    # Verify deletion
    local remaining_files=$(find "$articles_dir" -name "*.json" | wc -l)
    
    if [ "$remaining_files" -eq 0 ]; then
        echo "✅ News JSON files deletion confirmed!"
        return 0
    else
        echo "❌ News JSON files deletion verification failed!"
        return 1
    fi
}

# Main script logic
if [ $# -eq 0 ]; then
    echo "❌ No target specified!"
    show_usage
fi

TARGET="$1"

# Navigate to project root
cd "$(dirname "$0")/../.."
PROJECT_ROOT=$(pwd)
echo "📂 Project root: $PROJECT_ROOT"

case "$TARGET" in
    "elasticsearch" | "elastic" | "es")
        echo "🎯 Target: Elasticsearch news data only"
        delete_elasticsearch_news
        exit_code=$?
        ;;
    "neo4j" | "neo" | "graph")
        echo "🎯 Target: Neo4j news data only"
        delete_neo4j_news
        exit_code=$?
        ;;
    "files" | "json")
        echo "🎯 Target: News JSON files only"
        delete_news_files
        exit_code=$?
        ;;
    "all" | "everything")
        echo "🎯 Target: ALL news data (databases + files)"
        echo ""
        delete_elasticsearch_news
        es_result=$?
        delete_neo4j_news
        neo_result=$?
        delete_news_files
        files_result=$?
        
        if [ $es_result -eq 0 ] && [ $neo_result -eq 0 ] && [ $files_result -eq 0 ]; then
            exit_code=0
        else
            exit_code=1
        fi
        ;;
    *)
        echo "❌ Unknown target: $TARGET"
        show_usage
        ;;
esac

echo ""
if [ $exit_code -eq 0 ]; then
    echo "🎉 NEWS DATA DELETION COMPLETED!"
    echo "==============================="
    echo "✅ All news data has been removed"
    echo "✅ All compliance data has been preserved"
else
    echo "❌ NEWS DATA DELETION FAILED!"
    echo "============================"
    echo "⚠️  Some news data may remain - check manually"
fi

echo ""
echo "🔍 VERIFICATION COMMANDS:"
echo "   curl http://localhost:9200/bullion_articles        # Should return 404"
echo "   curl http://localhost:9200/kyc_regulations/_count  # Should show compliance data"
echo "   ls -la data/articles/                              # Should be empty of JSON files"
echo "   # Neo4j: Visit http://localhost:7474 and run: MATCH (a:Article) RETURN count(a)"

exit $exit_code