#!/usr/bin/env bash
set -euo pipefail

sudo apt update
sudo apt install -y git docker.io kubectl
sudo systemctl enable docker
sudo systemctl start docker
sudo usermod -aG docker "$USER"

if ! command -v minikube >/dev/null 2>&1; then
  sudo apt install -y minikube || true
fi
