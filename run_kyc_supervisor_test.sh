#!/bin/bash

# KYC Onboarding Supervisor Test Runner
# ====================================
# 
# This script runs the comprehensive unit test for the KYC onboarding supervisor
# and generates a detailed test report.

echo "🚀 KYC Onboarding Supervisor Test Runner"
echo "========================================"

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found. Please run 'python -m venv .venv' first."
    exit 1
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source .venv/bin/activate

# Check if required packages are installed
echo "📦 Checking dependencies..."
python -c "import sys; sys.path.append('.'); from src.agents.kyc.kyc_onboarding_supervisor import SimpleOnboardingSupervisor" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ KYC supervisor not importable. Please check your environment setup."
    exit 1
fi

# Create test results directory
mkdir -p test_results

# Run the test with output redirection
echo "🧪 Running KYC Onboarding Supervisor Unit Test..."
echo "   📋 Test file: tests/test_kyc_onboarding_supervisor.py"
echo "   📄 Output will be saved to: test_results/kyc_supervisor_test_results.txt"
echo ""

# Run test and capture output
python tests/test_kyc_onboarding_supervisor.py 2>&1 | tee test_results/kyc_supervisor_test_results.txt

# Check test result
if [ ${PIPESTATUS[0]} -eq 0 ]; then
    echo ""
    echo "✅ Test completed successfully!"
    echo "📄 Full test results saved to: test_results/kyc_supervisor_test_results.txt"
    
    # Generate summary
    echo ""
    echo "📊 Test Summary:"
    echo "==============="
    
    # Count test cases
    TEST_CASES=$(grep -c "TEST CASE #" test_results/kyc_supervisor_test_results.txt)
    COMPLETED_CASES=$(grep -c "TEST CASE.*COMPLETED" test_results/kyc_supervisor_test_results.txt)
    FAILED_CASES=$(grep -c "TEST CASE.*FAILED" test_results/kyc_supervisor_test_results.txt)
    
    echo "   📋 Total Test Cases: $TEST_CASES"
    echo "   ✅ Completed Successfully: $COMPLETED_CASES"
    echo "   ❌ Failed: $FAILED_CASES"
    
    # Check for workflow completion
    if grep -q "ALL TESTS COMPLETED SUCCESSFULLY" test_results/kyc_supervisor_test_results.txt; then
        echo "   🎉 Overall Test Suite: PASSED"
    else
        echo "   ⚠️ Overall Test Suite: Some issues detected"
    fi
    
    # Show key components tested
    echo ""
    echo "🔧 Components Tested:"
    echo "   📄 Document Assessment Worker"
    echo "   🔍 Third-Party KYC Worker" 
    echo "   ⚖️ Risk Evaluation Workers (Search + Assimilate)"
    echo "   🎯 Supervisor Routing Decisions"
    echo "   📋 State Management"
    echo "   📧 Correspondence Logging"
    
else
    echo ""
    echo "❌ Test failed with errors!"
    echo "📄 Check test_results/kyc_supervisor_test_results.txt for details"
    exit 1
fi

echo ""
echo "🏁 Test run completed at $(date)"
echo "========================================"