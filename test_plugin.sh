#!/bin/bash
# Test script for the YANG to Pydantic plugin

echo "Testing YANG to Pydantic Plugin"
echo "================================"
echo ""

# Check if pyang is installed
if ! command -v pyang &> /dev/null; then
    echo "Error: pyang is not installed. Install it with: pip install pyang pydantic"
    exit 1
fi

# Test 1: Simple user model
echo "1. Generating Pydantic models from simple-user.yang..."
pyang --plugindir pyang_plugins -f pydantic examples/simple-user.yang -o user_models.py
if [ $? -eq 0 ]; then
    echo "   ✓ Generated user_models.py"
    echo ""
else
    echo "   ✗ Failed to generate user_models.py"
    exit 1
fi

# Test 2: Server model
echo "2. Generating Pydantic models from example-server.yang..."
pyang --plugindir pyang_plugins -f pydantic examples/example-server.yang -o server_models.py
if [ $? -eq 0 ]; then
    echo "   ✓ Generated server_models.py"
    echo ""
else
    echo "   ✗ Failed to generate server_models.py"
    exit 1
fi

# Test 3: With strict mode
echo "3. Generating with --pydantic-strict option..."
pyang --plugindir pyang_plugins -f pydantic --pydantic-strict examples/simple-user.yang -o user_models_strict.py
if [ $? -eq 0 ]; then
    echo "   ✓ Generated user_models_strict.py"
    echo ""
else
    echo "   ✗ Failed to generate user_models_strict.py"
    exit 1
fi

echo "All tests passed! ✓"
echo ""
echo "Generated files:"
ls -lh *_models*.py 2>/dev/null || echo "No model files generated yet"
