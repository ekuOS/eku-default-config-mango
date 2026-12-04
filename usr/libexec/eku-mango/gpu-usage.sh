#!/usr/bin/env bash
set -euo pipefail

# Discover the GPU by its sysfs counter; DRM card numbers can change on boot.
for counter in /sys/class/drm/card*/device/gpu_busy_percent; do
  if [[ -r "$counter" ]] && IFS= read -r usage < "$counter"; then
    if [[ "$usage" =~ ^[0-9]+$ ]]; then
      for clock in "${counter%/*}"/hwmon/hwmon*/freq1_input; do
        if [[ -r "$clock" ]] && IFS= read -r frequency < "$clock" && [[ "$frequency" =~ ^[0-9]+$ ]]; then
          printf '%s%% (%04d MHz)\n' "$usage" "$((10#$frequency / 1000000))"
          exit 0
        fi
      done
      printf '%s%% (N/A)\n' "$usage"
      exit 0
    fi
  fi
done
printf 'N/A\n'
