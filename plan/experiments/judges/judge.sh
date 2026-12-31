#!/bin/bash
# judge.sh rows|asm DIR NAME     translate, check, test one function
kind=$1; dir=$2; f=$3; L=/home/claude/lab/trial; C=/home/claude/lab/seed/target/release/canary; t=$(mktemp -d)
case $f in reverse|largest|merge|number|unlink|crc32|sum8) ;; *) echo "no such task: $f"; exit 2;; esac
log(){ echo "$(date +%s) $f $1" >> $dir/log; }
if [ $kind = rows ]; then
  src=$dir/$f.txt; [ -f $src ] || { echo "no file $src"; exit 2; }
  for m in 1 2; do /home/claude/now/Humboldt/humboldt run $L/rows.txt $src =$m --allow log --steps 100000000 --output $t/o$m 2>$t/err || { head -1 $t/err; log translate; exit 1; }; done
  for m in 1 2; do mkdir $t/$m; python3 -I - $t/o$m $t/$m $f <<'P' || { log translate; exit 1; }
import sys
b=open(sys.argv[1],'rb').read(); i=0
while i<len(b):
    j=b.index(b'\n',i); n=int.from_bytes(b[j+1:j+5],'little')
    if b[i:j].decode()==sys.argv[3]: open(f'{sys.argv[2]}/{sys.argv[3]}.bin','wb').write(b[j+5:j+5+n]); sys.exit(0)
    i=j+5+n
print('the file has no function', sys.argv[3]); sys.exit(1)
P
  done
  /home/claude/now/Humboldt/humboldt run $L/rows.txt $src =4 --allow log --output $t/map
else
  src=$dir/$f.s; [ -f $src ] || { echo "no file $src"; exit 2; }
  mkdir $t/1; as --64 $src -o $t/a.o 2>$t/err || { cat $t/err | head -5; log translate; exit 1; }
  objcopy -O binary -j .text $t/a.o $t/1/$f.bin
fi
ok=1
for m in 1 2; do [ -d $t/$m ] || continue; name=x86-64; [ $m = 2 ] && name=arm64
  timeout 100 $C adopt $t/$m/$f.bin $L/heads.json --machine $name -o $t/$m.canary > $t/out 2>&1; r=$(grep "^$f " $t/out)
  if echo "$r" | grep -q accepted; then echo "$name: accepted"; else
    at=$(echo "$r" | sed -n 's/.*refused at \(0x[0-9a-f]*\).*/\1/p'); echo "$name: ${r:-$(head -1 $t/out)}"
    if [ -n "$at" ]; then if [ $kind = rows ]; then l=$(python3 -I - $t/map $f $((at)) $m <<'P'
import sys
on=0; best=''
for x in open(sys.argv[1]):
    p=x.split()
    if len(p)==1: on=p[0]==sys.argv[2]
    elif on and sys.argv[4]=='1' and int(p[0])<=int(sys.argv[3]): best=p[1]
print(best)
P
); [ -n "$l" ] && { echo "  that is in line $l: $(sed -n ${l}p $src)"; }; else objdump -d -M intel $t/a.o | grep -i "^ *$(printf %x $((at))):" | sed 's/^/  that is /'; fi; fi; ok=0; fi
done
[ $ok = 1 ] || { log refused; exit 1; }
$C object $t/1.canary -o $t/f.o && gcc -O1 -w -DT_$f $L/harness.c $t/f.o -o $t/test && { r=$(timeout 60 $t/test); c=$?; [ $c -gt 1 ] && r="the test stopped with status $c"; echo "x86-64: $r"; [ $c = 0 ] || ok=0; }
if [ -f $t/2.canary ]; then $C object $t/2.canary -o $t/g.o && aarch64-linux-gnu-gcc -static -O1 -w -DT_$f $L/harness.c $t/g.o -o $t/testa && { r=$(NOTIME=1 timeout 200 qemu-aarch64 $t/testa); c=$?; echo "arm64: $r"; [ $c = 0 ] || ok=0; }; fi
[ $ok = 1 ] && { log done; echo DONE; } || log wrong
