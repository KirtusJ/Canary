# build.sh HUMBOLDT HUMBOLDT-FOLDER OUT: the canary command from tools/, with a humboldt command (0.6 or later) and the folder of its repository
set -e
cd "$(dirname "$0")/../.."
A=$(mktemp)
"$1" run tools/build.txt --read . --allow programs --allow log --memory 1000000000 --steps 100000000000 --output "$A"
"$1" run "$2/src/build.hb" "$A" --read "$2/src" --allow programs --output "$3"
chmod +x "$3"
