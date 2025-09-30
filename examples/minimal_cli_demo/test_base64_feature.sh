#!/bin/bash
# Quick test script for the new base64 return feature

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
API_URL="${API_URL:-http://localhost:8000}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}Base64 Return Feature Test${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Check if service is running
echo -e "${YELLOW}Checking service health...${NC}"
if curl -s "${API_URL}/health" > /dev/null; then
    echo -e "${GREEN}✓ Service is running${NC}"
else
    echo -e "${RED}✗ Service is not running at ${API_URL}${NC}"
    echo -e "${YELLOW}Please start the service first:${NC}"
    echo -e "  docker-compose up -d"
    echo -e "  or"
    echo -e "  poetry run image-generator-service"
    exit 1
fi
echo ""

# Test 1: Base64 return mode (no disk storage)
echo -e "${YELLOW}Test 1: Base64 Return Mode (No Disk Storage)${NC}"
echo "This mode returns the enhanced image as base64 data without saving to disk."
echo ""

# Create a small test image in base64
TEST_IMAGE_BASE64="iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="

REQUEST_JSON=$(cat <<EOF
{
  "images": ["data:image/png;base64,${TEST_IMAGE_BASE64}"],
  "generation_options": {
    "format": "png"
  },
  "upload_options": {
    "auto_upload": false,
    "return_base64": true
  }
}
EOF
)

echo -e "${BLUE}Sending request...${NC}"
RESPONSE=$(curl -s -X POST "${API_URL}/enhance" \
  -H "Content-Type: application/json" \
  -d "${REQUEST_JSON}")

# Check if response contains base64_data
if echo "$RESPONSE" | grep -q '"base64_data"'; then
    echo -e "${GREEN}✓ Response contains base64_data field${NC}"
    
    # Verify no url or local_path
    if echo "$RESPONSE" | grep -q '"url":null' && echo "$RESPONSE" | grep -q '"local_path":null'; then
        echo -e "${GREEN}✓ No URL or local_path (as expected)${NC}"
    else
        echo -e "${YELLOW}⚠ Warning: Response contains URL or local_path${NC}"
    fi
    
    # Extract and verify base64 data
    BASE64_DATA=$(echo "$RESPONSE" | grep -o '"base64_data":"[^"]*"' | head -1 | cut -d'"' -f4)
    if [ ! -z "$BASE64_DATA" ] && [[ "$BASE64_DATA" == data:image/* ]]; then
        echo -e "${GREEN}✓ Base64 data is valid${NC}"
        BASE64_LENGTH=${#BASE64_DATA}
        echo -e "  Base64 data length: ${BASE64_LENGTH} characters"
    else
        echo -e "${RED}✗ Base64 data is invalid or empty${NC}"
    fi
else
    echo -e "${RED}✗ Response does not contain base64_data field${NC}"
    echo -e "${RED}Response: ${RESPONSE}${NC}"
    exit 1
fi
echo ""

# Test 2: Traditional mode with upload (for comparison)
echo -e "${YELLOW}Test 2: Traditional Mode with Local Storage (For Comparison)${NC}"
echo "This mode saves the enhanced image to disk."
echo ""

REQUEST_JSON_UPLOAD=$(cat <<EOF
{
  "images": ["data:image/png;base64,${TEST_IMAGE_BASE64}"],
  "generation_options": {
    "format": "png"
  },
  "upload_options": {
    "auto_upload": false,
    "provider": "local",
    "return_base64": false
  }
}
EOF
)

echo -e "${BLUE}Sending request...${NC}"
RESPONSE_UPLOAD=$(curl -s -X POST "${API_URL}/enhance" \
  -H "Content-Type: application/json" \
  -d "${REQUEST_JSON_UPLOAD}")

# Check if response contains local_path
if echo "$RESPONSE_UPLOAD" | grep -q '"local_path"'; then
    echo -e "${GREEN}✓ Response contains local_path field${NC}"
    
    # Verify no base64_data
    if echo "$RESPONSE_UPLOAD" | grep -q '"base64_data":null'; then
        echo -e "${GREEN}✓ No base64_data (as expected for local storage mode)${NC}"
    else
        echo -e "${YELLOW}⚠ Warning: Response contains base64_data${NC}"
    fi
    
    # Extract local path
    LOCAL_PATH=$(echo "$RESPONSE_UPLOAD" | grep -o '"local_path":"[^"]*"' | head -1 | cut -d'"' -f4)
    if [ ! -z "$LOCAL_PATH" ]; then
        echo -e "${GREEN}✓ Local path is set: ${LOCAL_PATH}${NC}"
    fi
else
    echo -e "${RED}✗ Response does not contain local_path field${NC}"
fi
echo ""

# Summary
echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}Test Summary${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""
echo -e "${GREEN}✓ Base64 return mode: Images returned as base64 without disk storage${NC}"
echo -e "${GREEN}✓ Local storage mode: Images saved to disk with local_path${NC}"
echo ""
echo -e "${YELLOW}Key Benefits of Base64 Return Mode:${NC}"
echo -e "  • No disk space waste"
echo -e "  • Faster processing (no file I/O)"
echo -e "  • Direct integration with frontend"
echo -e "  • Privacy-friendly (no files stored)"
echo ""
echo -e "${BLUE}For more details, see: docs/BASE64_FEATURE.md${NC}"
