#!/bin/bash
# Upgrade MinerU environment to support CUDA (NVIDIA GPU)

VENV_PATH="/home/aagudelo/mineru_env"

echo "Activating virtual environment..."
source "$VENV_PATH/bin/activate"

echo "Uninstalling existing CPU-only torch..."
pip uninstall -y torch torchvision torchaudio

echo "Installing PyTorch with CUDA 12.1 support..."
# Using the stable URL for CUDA 12.1 which works well with modern RTX cards
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

echo "Verifying installation..."
python -c "import torch; print(f'Torch: {torch.__version__}, CUDA Available: {torch.cuda.is_available()}, Device: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'None'}')"

echo "Upgrade complete. Please restart the mineru_server.py process manually."
