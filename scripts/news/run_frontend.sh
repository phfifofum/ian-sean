#!/bin/bash

# Frontend Runner Script
# Starts the Vite development server for the database viewer

set -e

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_status() {
    local status=$1
    local message=$2
    case $status in
        "success") echo -e "${GREEN}✅ $message${NC}" ;;
        "error") echo -e "${RED}❌ $message${NC}" ;;
        "warning") echo -e "${YELLOW}⚠️  $message${NC}" ;;
        "info") echo -e "ℹ️  $message" ;;
    esac
}

# Check if we're in the right directory
if [ ! -f "$PROJECT_DIR/package.json" ]; then
    print_status "error" "Not in project root directory. Expected to find package.json"
    exit 1
fi

# Change to project directory
cd "$PROJECT_DIR"

print_status "info" "Starting frontend development server..."

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    print_status "info" "Installing dependencies..."
    npm install
    print_status "success" "Dependencies installed"
fi

# Start the Vite dev server
print_status "info" "Starting Vite dev server on http://localhost:3000..."
npm run dev