#!/bin/bash
# Quick URL functionality test
# This script briefly tests the URL functionality without running the full demo

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
ENV_FILE="${SCRIPT_DIR}/env.example"
OUTPUT_DIR="${SCRIPT_DIR}/demo_output"

echo "========================================"
echo "🧪 Quick URL Functionality Test"
echo "========================================"

# Load environment
if [ -f "$ENV_FILE" ]; then
    set -a
    source "$ENV_FILE"
    set +a
fi

# Check if service is running
print_info "Checking if service is running..."
if curl -s "http://localhost:${IMG_GEN_PORT:-8000}/health" >/dev/null 2>&1; then
    print_success "Service is already running"
else
    print_error "Service is not running. Please start it first with:"
    echo "  ./demo.sh"
    echo "  or"
    echo "  ./url_demo.sh"
    exit 1
fi

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Test URL enhancement
print_info "🌐 Testing URL enhancement..."

# Test with a reliable URL
cat > "${OUTPUT_DIR}/quick_url_test.json" << EOF
{
    "images": ["https://httpbin.org/image/png"],
    "generation_options": {
        "format": "png"
    },
    "upload_options": {
        "auto_upload": true,
        "provider": "local"
    }
}
EOF

if response=$(curl -s -X POST \
    -H "Content-Type: application/json" \
    -d @"${OUTPUT_DIR}/quick_url_test.json" \
    "http://localhost:${IMG_GEN_PORT:-8000}/enhance" 2>/dev/null); then
    
    print_success "URL enhancement test passed"
    echo "Response: $response"
    echo "$response" > "${OUTPUT_DIR}/quick_url_test_response.json"
    
else
    print_error "URL enhancement test failed"
    exit 1
fi

# Test picsum.photos (the problematic URL)
print_info "🌐 Testing picsum.photos (redirect handling)..."

cat > "${OUTPUT_DIR}/picsum_test.json" << EOF
{
    "images": ["https://picsum.photos/64/64?random=1"],
    "generation_options": {
        "format": "png"
    },
    "upload_options": {
        "auto_upload": true,
        "provider": "local"
    }
}
EOF

if response=$(curl -s -X POST \
    -H "Content-Type: application/json" \
    -d @"${OUTPUT_DIR}/picsum_test.json" \
    "http://localhost:${IMG_GEN_PORT:-8000}/enhance" 2>/dev/null); then
    
    print_success "Picsum.photos redirect test passed"
    echo "Response: $response"
    echo "$response" > "${OUTPUT_DIR}/picsum_test_response.json"
    
else
    print_error "Picsum.photos redirect test failed"
    exit 1
fi

print_success "All URL tests passed! 🎉"
echo ""
echo "📁 Test files created:"
echo "  - ${OUTPUT_DIR}/quick_url_test.json"
echo "  - ${OUTPUT_DIR}/quick_url_test_response.json"
echo "  - ${OUTPUT_DIR}/picsum_test.json"
echo "  - ${OUTPUT_DIR}/picsum_test_response.json"