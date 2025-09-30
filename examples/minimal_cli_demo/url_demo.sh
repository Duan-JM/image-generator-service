#!/bin/bash
# Image Enhancement Service - URL Demo
# This script demonstrates URL image input functionality

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
ENV_FILE="${SCRIPT_DIR}/env.example"
OUTPUT_DIR="${SCRIPT_DIR}/demo_output"

# Function to print colored messages
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to wait for service to be ready
wait_for_service() {
    local max_attempts=30
    local attempt=1
    local port=${IMG_GEN_PORT:-8000}
    
    print_info "Waiting for service to start on port ${port}..."
    
    while [ $attempt -le $max_attempts ]; do
        if curl -s "http://localhost:${port}/health" >/dev/null 2>&1; then
            print_success "Service is ready!"
            return 0
        fi
        
        echo -n "."
        sleep 2
        attempt=$((attempt + 1))
    done
    
    print_error "Service failed to start after ${max_attempts} attempts"
    return 1
}

# Function to stop service
stop_service() {
    print_info "Stopping service..."
    if [ ! -z "$SERVICE_PID" ]; then
        kill $SERVICE_PID 2>/dev/null
        wait $SERVICE_PID 2>/dev/null
        print_success "Service stopped"
    fi
}

# Function to test URL image enhancement
test_url_enhancement() {
    local url="$1"
    local description="$2"
    local output_file="$3"
    
    echo ""
    print_info "🌐 Testing URL image enhancement: $description"
    print_info "URL: $url"
    
    # Create URL enhancement request
    cat > "${OUTPUT_DIR}/${output_file}" << EOF
{
    "images": ["$url"],
    "generation_options": {
        "format": "png"
    },
    "upload_options": {
        "auto_upload": true,
        "provider": "local"
    }
}
EOF
    
    if enhancement_response=$(curl -s -X POST \
        -H "Content-Type: application/json" \
        -d @"${OUTPUT_DIR}/${output_file}" \
        "http://localhost:${IMG_GEN_PORT}/enhance" 2>/dev/null); then
        
        print_success "URL image enhancement completed for: $description"
        echo "Response: $enhancement_response"
        
        # Save response to file
        echo "$enhancement_response" > "${OUTPUT_DIR}/${output_file%.json}_response.json"
        print_info "Response saved to: ${OUTPUT_DIR}/${output_file%.json}_response.json"
        
        return 0
    else
        print_warning "URL image enhancement failed for: $description"
        print_info "This might be due to network issues or unsupported image format"
        return 1
    fi
}

# Function to test mixed input (URL + base64)
test_mixed_input() {
    echo ""
    print_info "🔀 Testing mixed input (URL + Base64)..."
    
    local sample_base64=""
    if [ -f "${SCRIPT_DIR}/sample_image_base64.txt" ]; then
        sample_base64=$(cat "${SCRIPT_DIR}/sample_image_base64.txt")
    else
        # Fallback to minimal base64 image
        sample_base64="iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    fi
    
    # Create mixed input request
    cat > "${OUTPUT_DIR}/mixed_input_request.json" << EOF
{
    "images": [
        "https://picsum.photos/64/64?random=1",
        "data:image/png;base64,${sample_base64}"
    ],
    "generation_options": {
        "format": "png"
    },
    "upload_options": {
        "auto_upload": true,
        "provider": "local"
    }
}
EOF
    
    if enhancement_response=$(curl -s -X POST \
        -H "Content-Type: application/json" \
        -d @"${OUTPUT_DIR}/mixed_input_request.json" \
        "http://localhost:${IMG_GEN_PORT}/enhance" 2>/dev/null); then
        
        print_success "Mixed input enhancement completed"
        echo "Response: $enhancement_response"
        
        # Save response to file
        echo "$enhancement_response" > "${OUTPUT_DIR}/mixed_input_response.json"
        print_info "Response saved to: ${OUTPUT_DIR}/mixed_input_response.json"
        
    else
        print_warning "Mixed input enhancement failed"
    fi
}

# Trap to cleanup on exit
trap stop_service EXIT

# Main demo function
main() {
    echo "=================================================="
    echo "🌐 Image Enhancement Service - URL Demo"
    echo "=================================================="
    
    # Check prerequisites
    print_info "Checking prerequisites..."
    
    if ! command_exists "poetry"; then
        print_error "Poetry is not installed. Please install Poetry first:"
        echo "  curl -sSL https://install.python-poetry.org | python3 -"
        exit 1
    fi
    
    if ! command_exists "curl"; then
        print_error "curl is not installed. Please install curl first."
        exit 1
    fi
    
    # Change to project root directory
    cd "$PROJECT_ROOT" || {
        print_error "Could not change to project directory: $PROJECT_ROOT"
        exit 1
    }
    
    # Load environment variables from demo config
    if [ -f "$ENV_FILE" ]; then
        print_info "Loading environment configuration from $(basename $ENV_FILE)..."
        # Export environment variables
        set -a
        source "$ENV_FILE"
        set +a
    else
        print_error "Environment file not found: $ENV_FILE"
        exit 1
    fi
    
    # Create output directory
    mkdir -p "$OUTPUT_DIR"
    
    # Install dependencies
    print_info "Installing dependencies..."
    if ! poetry install; then
        print_error "Failed to install dependencies"
        exit 1
    fi
    
    print_success "Dependencies installed successfully"
    
    # Start the service in background
    print_info "Starting Image Enhancement Service..."
    export PYTHONPATH="$PROJECT_ROOT/src:$PYTHONPATH"
    
    # Start service with CLI
    poetry run python -m image_generator_service.cli \
        --host "${IMG_GEN_HOST}" \
        --port "${IMG_GEN_PORT}" \
        --workers "${IMG_GEN_WORKERS}" \
        --model "${IMG_GEN_MODEL_NAME}" \
        --device "${IMG_GEN_DEVICE}" \
        --model-cache-dir "${IMG_GEN_MODEL_CACHE_DIR}" \
        --image-host-provider "${IMG_GEN_IMAGE_HOST_PROVIDER}" \
        --local-save-path "${OUTPUT_DIR}" \
        --log-level "${IMG_GEN_LOG_LEVEL}" \
        --single-process \
        --dev > "${OUTPUT_DIR}/service.log" 2>&1 &
    
    SERVICE_PID=$!
    
    # Wait for service to be ready
    if ! wait_for_service; then
        print_error "Service failed to start. Check logs in ${OUTPUT_DIR}/service.log"
        cat "${OUTPUT_DIR}/service.log"
        exit 1
    fi
    
    # Demo: Health check
    print_info "🩺 Checking service health..."
    if health_response=$(curl -s "http://localhost:${IMG_GEN_PORT}/health"); then
        print_success "Health check passed"
        echo "Response: $health_response"
    else
        print_error "Health check failed"
        exit 1
    fi
    
    echo ""
    echo "=============================================="
    echo "🌐 URL Image Enhancement Examples"
    echo "=============================================="
    
    # Test different URL sources
    print_info "Testing various online image sources..."
    
    # Test 1: Via Placeholder (most reliable)
    test_url_enhancement \
        "https://via.placeholder.com/64x64.png" \
        "Via Placeholder image (64x64)" \
        "url_test_placeholder.json"
    
    # Test 2: HTTPBin image (if available)
    test_url_enhancement \
        "https://httpbin.org/image/png" \
        "HTTPBin PNG image" \
        "url_test_httpbin.json"
    
    # Test 3: Lorem Picsum (requires redirect handling)
    test_url_enhancement \
        "https://picsum.photos/64/64?random=1" \
        "Random placeholder image (64x64)" \
        "url_test_picsum.json"
    
    # Test 4: Mixed input demonstration
    test_mixed_input
    
    echo ""
    echo "=============================================="
    echo "📝 Manual URL Testing Examples"
    echo "=============================================="
    
    print_info "You can test more URLs manually using curl:"
    echo ""
    echo "1. Test with a specific image URL:"
    echo "   curl -X POST http://localhost:${IMG_GEN_PORT}/enhance \\"
    echo "     -H 'Content-Type: application/json' \\"
    echo "     -d '{\"images\": [\"https://picsum.photos/100/100\"], \"generation_options\": {\"format\": \"png\"}, \"upload_options\": {\"auto_upload\": true, \"provider\": \"local\"}}'"
    echo ""
    echo "2. Test with multiple URLs:"
    echo "   curl -X POST http://localhost:${IMG_GEN_PORT}/enhance \\"
    echo "     -H 'Content-Type: application/json' \\"
    echo "     -d '{\"images\": [\"https://picsum.photos/64/64?random=1\", \"https://picsum.photos/64/64?random=2\"], \"generation_options\": {\"format\": \"png\"}, \"upload_options\": {\"auto_upload\": true, \"provider\": \"local\"}}'"
    echo ""
    echo "3. Test mixed input (URL + Base64):"
    echo "   curl -X POST http://localhost:${IMG_GEN_PORT}/enhance \\"
    echo "     -H 'Content-Type: application/json' \\"
    echo "     -d '{\"images\": [\"https://picsum.photos/64/64\", \"data:image/png;base64,\$(cat ${SCRIPT_DIR}/sample_image_base64.txt)\"], \"generation_options\": {\"format\": \"png\"}, \"upload_options\": {\"auto_upload\": true, \"provider\": \"local\"}}'"
    echo ""
    
    print_info "💡 URL Image Support Features:"
    echo "  ✅ HTTP/HTTPS URLs"
    echo "  ✅ PNG, JPEG, WebP, BMP, TIFF formats"
    echo "  ✅ Mixed input (URLs + Base64)"
    echo "  ✅ Automatic image validation"
    echo "  ✅ Error handling for invalid URLs"
    echo "  ✅ Timeout protection"
    echo "  ✅ Size limits enforcement"
    echo ""
    
    print_info "📁 Output Files:"
    echo "  - Service log: ${OUTPUT_DIR}/service.log"
    echo "  - URL test requests: ${OUTPUT_DIR}/url_test_*.json"
    echo "  - Enhancement responses: ${OUTPUT_DIR}/*_response.json"
    echo "  - Enhanced images: ${OUTPUT_DIR}/enhanced_images/"
    echo ""
    
    # Keep service running for manual testing
    print_info "Service is running on http://localhost:${IMG_GEN_PORT}"
    print_info "Press Ctrl+C to stop the service..."
    wait $SERVICE_PID
}

# Run the demo
main "$@"