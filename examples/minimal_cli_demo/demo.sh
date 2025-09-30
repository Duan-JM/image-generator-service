#!/bin/bash
# Image Enhancement Service - Minimal CLI Demo
# This script demonstrates basic usage of the image enhancement service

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

# Trap to cleanup on exit
trap stop_service EXIT

# Main demo function
main() {
    echo "=============================================="
    echo "🎨 Image Enhancement Service - Minimal Demo"
    echo "=============================================="
    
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
    
    # Demo: List available models
    print_info "📋 Listing available models..."
    if models_response=$(curl -s "http://localhost:${IMG_GEN_PORT}/models"); then
        print_success "Models list retrieved"
        echo "Response: $models_response"
    else
        print_error "Failed to get models list"
    fi
    
    echo ""
    
    # Demo: Image enhancement (using the sample image)
    print_info "🖼️  Testing image enhancement with Base64..."
    
    # Use the sample image base64 data if available
    if [ -f "${SCRIPT_DIR}/sample_image_base64.txt" ]; then
        SAMPLE_IMAGE_DATA=$(cat "${SCRIPT_DIR}/sample_image_base64.txt")
        print_info "Using sample image (64x64 pixels) for enhancement demo"
    else
        # Fallback to a minimal 1x1 pixel image
        SAMPLE_IMAGE_DATA="iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        print_warning "Sample image file not found, using minimal 1x1 pixel image"
    fi
    
    # Create image enhancement request
    cat > "${OUTPUT_DIR}/test_request.json" << EOF
{
    "images": ["data:image/png;base64,${SAMPLE_IMAGE_DATA}"],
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
        -d @"${OUTPUT_DIR}/test_request.json" \
        "http://localhost:${IMG_GEN_PORT}/enhance"); then
        
        print_success "Base64 image enhancement completed"
        echo "Response: $enhancement_response"
        
        # Save response to file
        echo "$enhancement_response" > "${OUTPUT_DIR}/enhancement_response.json"
        print_info "Response saved to: ${OUTPUT_DIR}/enhancement_response.json"
        
    else
        print_warning "Base64 image enhancement request failed (this might be expected in a minimal demo)"
        print_info "The service is running but might need a real image file for enhancement"
    fi
    
    echo ""
    
    # Demo: URL image enhancement
    print_info "🌐 Testing URL image enhancement..."
    
    # Create URL enhancement request using a more reliable placeholder service
    cat > "${OUTPUT_DIR}/url_test_request.json" << EOF
{
    "images": ["https://via.placeholder.com/64x64.png"],
    "generation_options": {
        "format": "png"
    },
    "upload_options": {
        "auto_upload": true,
        "provider": "local"
    }
}
EOF
    
    if url_enhancement_response=$(curl -s -X POST \
        -H "Content-Type: application/json" \
        -d @"${OUTPUT_DIR}/url_test_request.json" \
        "http://localhost:${IMG_GEN_PORT}/enhance" 2>/dev/null); then
        
        print_success "URL image enhancement completed"
        echo "Response: $url_enhancement_response"
        
        # Save response to file
        echo "$url_enhancement_response" > "${OUTPUT_DIR}/url_enhancement_response.json"
        print_info "URL response saved to: ${OUTPUT_DIR}/url_enhancement_response.json"
        
    else
        print_warning "URL image enhancement failed (network issues or service limitations)"
        print_info "This is normal if there are network connectivity issues"
    fi
    
    echo ""
    
    # Demo: Show service information
    print_info "ℹ️  Service Information:"
    echo "  - Host: ${IMG_GEN_HOST}"
    echo "  - Port: ${IMG_GEN_PORT}"
    echo "  - Model: ${IMG_GEN_MODEL_NAME}"
    echo "  - Device: ${IMG_GEN_DEVICE}"
    echo "  - Output Directory: ${OUTPUT_DIR}"
    echo "  - Log File: ${OUTPUT_DIR}/service.log"
    
    echo ""
    
    # Instructions for manual testing
    print_info "🧪 Manual Testing:"
    echo "The service is now running! You can test it manually:"
    echo ""
    echo "1. Health Check:"
    echo "   curl http://localhost:${IMG_GEN_PORT}/health"
    echo ""
    echo "2. List Models:"
    echo "   curl http://localhost:${IMG_GEN_PORT}/models"
    echo ""
    echo "3. Enhance an image (using Base64):"
    echo "   curl -X POST http://localhost:${IMG_GEN_PORT}/enhance \\"
    echo "     -H 'Content-Type: application/json' \\"
    echo "     -d '{\"images\": [\"data:image/png;base64,\$(cat ${SCRIPT_DIR}/sample_image_base64.txt)\"], \"generation_options\": {\"format\": \"png\"}, \"upload_options\": {\"auto_upload\": true, \"provider\": \"local\"}}'"
    echo ""
    echo "4. Enhance an image (using URL):"
    echo "   curl -X POST http://localhost:${IMG_GEN_PORT}/enhance \\"
    echo "     -H 'Content-Type: application/json' \\"
    echo "     -d '{\"images\": [\"https://picsum.photos/100/100\"], \"generation_options\": {\"format\": \"png\"}, \"upload_options\": {\"auto_upload\": true, \"provider\": \"local\"}}'"
    echo ""
    echo "5. Mixed input (URL + Base64):"
    echo "   curl -X POST http://localhost:${IMG_GEN_PORT}/enhance \\"
    echo "     -H 'Content-Type: application/json' \\"
    echo "     -d '{\"images\": [\"https://picsum.photos/64/64\", \"data:image/png;base64,\$(cat ${SCRIPT_DIR}/sample_image_base64.txt)\"], \"generation_options\": {\"format\": \"png\"}, \"upload_options\": {\"auto_upload\": true, \"provider\": \"local\"}}'"
    echo ""
    echo "💡 For more URL examples, run: ./url_demo.sh"
    echo ""
    
    # Keep service running
    print_info "Service is running. Press Ctrl+C to stop..."
    wait $SERVICE_PID
}

# Run the demo
main "$@"