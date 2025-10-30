#!/bin/bash

# Parallel unstake script for netuid 79
# Usage: ./unstake_parallel.sh

echo "=========================================="
echo "Parallel Unstake Script"
echo "=========================================="
echo ""

# Prompt for password once
read -sp "Enter coldkey password: " PASSWORD
echo ""
echo ""

# List of coldkeys to unstake
COLDKEYS=("010-001" "010-002" "79-001" "79-002" "79-003" "79-004" "47-001" "102-001")
NETUID=79

echo "Starting unstake for ${#COLDKEYS[@]} coldkeys..."
echo ""

# Array to store PIDs
pids=()

# Run all unstake commands in parallel
for coldkey in "${COLDKEYS[@]}"; do
    echo "🚀 Starting unstake for $coldkey..."
    echo "$PASSWORD" | python main.py unstake --coldkey "$coldkey" --netuid $NETUID > "unstake_${coldkey}.log" 2>&1 &
    pids+=($!)
done

echo ""
echo "All unstake processes started!"
echo "Waiting for completion..."
echo ""

# Wait for all background processes and track results
failed=0
for i in "${!pids[@]}"; do
    pid=${pids[$i]}
    coldkey=${COLDKEYS[$i]}
    
    if wait $pid; then
        echo "✅ $coldkey - COMPLETED"
    else
        echo "❌ $coldkey - FAILED (check unstake_${coldkey}.log)"
        failed=$((failed + 1))
    fi
done

echo ""
echo "=========================================="
echo "Summary:"
echo "Total: ${#COLDKEYS[@]}"
echo "Success: $((${#COLDKEYS[@]} - failed))"
echo "Failed: $failed"
echo "=========================================="
echo ""
echo "Check individual logs: unstake_*.log"

