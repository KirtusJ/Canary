# look.sh HUMBOLDT TEXT 1|2: what the scout believes about each link of a text of rows, round by round, and what it still needs.
# 1 for x86-64, 2 for ARM64. It works on a copy of tools/
set -e
H=$(realpath "$1"); F=$(realpath "$2"); M=$3; HERE=$(cd "$(dirname "$0")" && pwd); R=$(cd "$HERE/../../.." && pwd)
W=$(mktemp -d); cp "$R"/tools/*.txt "$W"; cd "$W"
python3 -I "$HERE/look.py" "$W" $M
for f in look rows table; do "$H" make $f.txt > /dev/null; done
"$H" run table.hb "$R/rules/x86-64.txt" "$R/rules/arm64.txt" --steps 100000000000 --output table.bin
"$H" run rows.hb "$F" =$M --output draft --steps 100000000000
"$H" run look.hb table.bin draft --allow log --steps 1000000000000 2>&1 > /dev/null | cat
