#!/usr/bin/env bash
set -euo pipefail

IP="$(minikube ip)"
LINE="$IP cinema.local"

if ! grep -q "cinema.local" /etc/hosts; then
  echo "$LINE" | sudo tee -a /etc/hosts >/dev/null
else
  sudo sed -i "s/.*cinema\.local.*/$LINE/g" /etc/hosts
fi
