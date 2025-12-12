#!/usr/bin/env bash
set -euo pipefail

minikube start
minikube addons enable ingress

sudo mkdir -p /mnt/cinema-data || true
sudo chmod 777 /mnt/cinema-data || true

kubectl apply -f k8s/base/namespace-staging.yaml
kubectl apply -f k8s/base/namespace-production.yaml
kubectl apply -f k8s/base/pv.yaml

eval "$(minikube -p minikube docker-env)"
docker build -t cinema:local .

kubectl apply -k k8s/overlays/staging
kubectl apply -k k8s/overlays/production

echo "MINIKUBE_IP=$(minikube ip)"
