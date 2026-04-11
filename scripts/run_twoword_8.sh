#!/usr/bin/env bash
set -euo pipefail
cd /opt/domain-scanner
exec stdbuf -oL ./scanner -dict dicts/twoword_8.txt -s .com -workers 12 -delay 200 -force | tee -a logs/twoword_8.log
