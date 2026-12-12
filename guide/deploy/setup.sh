#!/usr/bin/env bash
set -e

chmod +x ./LetoAPI/scripts/setup.sh
chmod +x ./LetoCore/scripts/setup.sh
chmod +x ./LetoUI/scripts/setup.sh
chmod +x ./LetoOS/scripts/setup.sh
chmod +x ./leto-console/scripts/setup.sh

chmod +x ./LetoAPI/scripts/preset_setup.sh
chmod +x ./LetoCore/scripts/preset_setup.sh
chmod +x ./LetoUI/scripts/preset_setup.sh
chmod +x ./LetoOS/scripts/preset_setup.sh
chmod +x ./leto-console/scripts/preset_setup.sh

./LetoAPI/scripts/setup.sh
./LetoCore/scripts/setup.sh
./LetoUI/scripts/setup.sh
./LetoOS/scripts/setup.sh
./leto-console/scripts/setup.sh

echo
echo [LetoSDK] Сборка успешно завершена!
