#!/bin/bash
set -e

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${GREEN}Starting Image Enhancement Service...${NC}"

# GPU/CPU Detection and Device Auto-Selection
echo -e "${BLUE}Detecting compute device...${NC}"
DEVICE="cpu"

# Check if IMG_ENHANCE_DEVICE is already set and not "auto"
if [ "${IMG_ENHANCE_DEVICE:-auto}" != "auto" ]; then
    echo -e "${YELLOW}Device forced to: ${IMG_ENHANCE_DEVICE}${NC}"
    DEVICE="${IMG_ENHANCE_DEVICE}"
else
    # Auto-detect GPU availability
    if command -v nvidia-smi >/dev/null 2>&1; then
        if nvidia-smi >/dev/null 2>&1; then
            echo -e "${GREEN}✅ NVIDIA GPU detected and available${NC}"
            DEVICE="cuda"
            export IMG_ENHANCE_DEVICE="cuda"
        else
            echo -e "${YELLOW}⚠️  nvidia-smi found but GPU not accessible${NC}"
        fi
    elif python3 -c "import torch; print('MPS available:', torch.backends.mps.is_available())" 2>/dev/null | grep -q "True"; then
        echo -e "${GREEN}✅ Apple Metal Performance Shaders (MPS) detected${NC}"
        DEVICE="mps"
        export IMG_ENHANCE_DEVICE="mps"
    else
        echo -e "${YELLOW}❌ No GPU detected, using CPU${NC}"
    fi
fi

echo -e "${GREEN}Selected device: ${DEVICE}${NC}"

# Check if model exists
MODEL_PATH="/app/models/models--caidas--swin2SR-lightweight-x2-64"
if [ ! -d "$MODEL_PATH" ]; then
    echo -e "${YELLOW}Model not found in cache, it will be downloaded on first request...${NC}"
else
    echo -e "${GREEN}Model found in cache: $MODEL_PATH${NC}"
fi

# Start the application
echo -e "${GREEN}Starting application with device: ${DEVICE}${NC}"
exec "$@"