#!/bin/bash
# Test script for advanced YANG to Pydantic features (uses and augments)

echo "Testing Advanced YANG to Pydantic Features"
echo "==========================================="
echo ""

# Activate virtual environment
source .venv/bin/activate

# Test 1: Uses statement expansion
echo "1. Testing 'uses' statement expansion..."
echo "   Converting network-interface.yang (uses groupings from network-common.yang)"
pyang --plugindir pyang_plugins -p examples -f pydantic \
    examples/network-common.yang \
    examples/network-interface.yang \
    -o network_models.py

if [ $? -eq 0 ]; then
    echo "   ✓ Generated network_models.py"

    # Check if uses was expanded
    if grep -q "Expanded from uses: net-common" network_models.py; then
        echo "   ✓ Uses statements properly expanded"
    else
        echo "   ✗ Uses statements not expanded"
        exit 1
    fi
else
    echo "   ✗ Failed to generate models"
    exit 1
fi
echo ""

# Test 2: Augment statement support
echo "2. Testing 'augment' statement support..."
echo "   Converting network-extensions.yang (augments network-interface)"
pyang --plugindir pyang_plugins -p examples -f pydantic \
    examples/network-common.yang \
    examples/network-interface.yang \
    examples/network-extensions.yang \
    -o network_models_augmented.py 2>&1

# Check exit code from pyang (stored before grep)
pyang_exit=$?
if [ $pyang_exit -eq 0 ]; then
    echo "   ✓ Generated network_models_augmented.py"

    # Check if augments were applied
    if grep -q "Augmented fields from:" network_models_augmented.py; then
        echo "   ✓ Augments properly applied"
    else
        echo "   ✗ Augments not applied"
        exit 1
    fi

    # Check if Statistics class was created from augment
    if grep -q "class Statistics" network_models_augmented.py; then
        echo "   ✓ Augmented containers generated"
    else
        echo "   ✗ Augmented containers not generated"
        exit 1
    fi
else
    echo "   ✗ Failed to generate models"
    exit 1
fi
echo ""

# Test 3: Verify Python syntax
echo "3. Verifying generated Python code..."
python3 -m py_compile network_models.py
if [ $? -eq 0 ]; then
    echo "   ✓ network_models.py is valid Python"
else
    echo "   ✗ network_models.py has syntax errors"
    exit 1
fi

python3 -m py_compile network_models_augmented.py
if [ $? -eq 0 ]; then
    echo "   ✓ network_models_augmented.py is valid Python"
else
    echo "   ✗ network_models_augmented.py has syntax errors"
    exit 1
fi
echo ""

# Test 4: Verify with Pydantic
echo "4. Testing with Pydantic runtime..."
python3 << 'EOF'
import sys
sys.path.insert(0, '.')

# Import the generated models
from network_models_augmented import Interface, InterfaceType, Ipv4, Qos, Statistics

# Create an interface instance with uses and augmented fields
interface = Interface(
    # From uses: net-common:common-metadata
    name="eth0",
    description="Primary network interface",
    enabled=True,
    # Regular fields
    type=InterfaceType.ETHERNET,
    mac_address="00:11:22:33:44:55",
    mtu=1500,
    # Nested container with uses
    ipv4=Ipv4(
        address="192.168.1.100",
        netmask="255.255.255.0",
        gateway="192.168.1.1",
        dhcp_enabled=False,
        # Augmented fields in ipv4
        dns_search_domain="example.com",
        dns_suffixes=["local", "internal"]
    ),
    # QoS with uses and augments
    qos=Qos(
        max_upload=100,
        max_download=1000,
        priority=5,
        # Augmented fields in qos
        traffic_shaping=True,
        burst_size=1024
    ),
    dns_servers=["8.8.8.8", "8.8.4.4"],
    # Augmented fields in interface
    statistics=Statistics(
        packets_sent=1000000,
        packets_received=2000000,
        bytes_sent=500000000,
        bytes_received=1000000000,
        errors=5
    ),
    last_status_change="2024-01-01T12:00:00Z"
)

# Validate and serialize
print("✓ Successfully created Interface instance with:")
print(f"  - Uses expanded fields (name, description, enabled)")
print(f"  - Augmented fields (statistics, last_status_change)")
print(f"  - Nested uses expansions (ipv4, qos)")
print(f"  - Nested augments (dns_search_domain, traffic_shaping)")

# Test JSON serialization
json_output = interface.model_dump_json(indent=2)
print("\n✓ Successfully serialized to JSON")

# Test validation
try:
    # This should fail - invalid type
    bad_interface = Interface(
        name="test",
        type="invalid_type",  # Should fail enum validation
        mac_address="test"
    )
    print("✗ Validation should have failed")
    sys.exit(1)
except Exception as e:
    print("✓ Pydantic validation working correctly")

print("\nAll Pydantic runtime tests passed!")
EOF

if [ $? -eq 0 ]; then
    echo ""
else
    echo "   ✗ Pydantic runtime test failed"
    exit 1
fi

echo ""
echo "All advanced feature tests passed! ✓"
echo ""
echo "Summary:"
echo "  ✓ Uses statements are properly expanded"
echo "  ✓ Augments are correctly applied"
echo "  ✓ Generated code is valid Python"
echo "  ✓ Pydantic validation works as expected"
echo ""
echo "Generated files:"
ls -lh network_models*.py
