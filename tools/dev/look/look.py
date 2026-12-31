# Makes look.txt out of scout.txt: the same scout, which also says what it believes and what it needs. See look.sh
import sys
W=sys.argv[1]
import re
t=open(W+'/fill.txt').read()
assert t.count("if what == 1 { if provable(s, A) { return write_reason(s) } if by_contradiction(s, A) { return write_reason(s) } if by_conc")==1
t=t.replace("    if what == 1 { if provable(s, A) { return write_reason(s) } if by_contradiction(s, A) { return write_reason(s) } if by_conclusions(s, A) { return 1 } return put_byte(s, 254) }",'''    if what == 1 { if provable(s, A) { return write_reason(s) }
        if get8(s[0], HERE) >= 0 and kind(s[10]) == 3 or 1 { log("goal at ") log(decimal(get8(s[0], HERE))) log(": ") say_t(s[0], A) for q in 0 .. get8(s[0], FACTS) { log("\\n   ") log_s(s[0], FACT + q * 128) } log("\\n") }
        return put_byte(s, 254) }''')
t+='''
fn log_n(w, a) { h = get8(w, a + 8) if h == sar(get8(w, a), 63) { log(decimal(get8(w, a))) } else { log("[") log(decimal(h)) log(":") log(decimal(get8(w, a))) log("]") } }
fn log_s(w, r) { n = get8(w, r) for i in 0 .. n { log_n(w, r + 32 + i * 16) log("*x") log(decimal(w[r + 8 + i])) log(" + ") } log_n(w, r + 16) }
fn say_t(w, t) { n = get8(w, t + 16) for i in 0 .. n { x = w[t + 24 + i] f = t + 544 + x * 16 if none(w, f) { continue } log_n(w, f) log("*x") log(decimal(x)) log(" + ") } log_n(w, t) }
'''
open(W+'/filld.txt','w').write(t)
for a in ('noarm','nox86'):
    b={'noarm':'x86, noarm','nox86':'nox86, arm'}[a]
    q=open(W+'/scout.txt').read().replace('use x86, arm, fill','use '+b+', filld'); assert 'filld' in q
    open(W+'/sd_%s.txt'%a,'w').write(q)

import shutil
shutil.copy(W+('/sd_noarm.txt' if sys.argv[2]=='1' else '/sd_nox86.txt'), W+'/look.txt')
t=open(W+'/look.txt').read()
a="        if not settled(s, f) { return 0 }\n        if v(s, NEWPART) { return 1 }\n        if done_already(s, f) { return 1 }\n        for i in 0 .. n { closer(s, i) }\n"
assert t.count(a)==1
t=t.replace(a,"        log(\"round \") log(decimal(round_)) log(\"\\n\") all_told(s)\n"+a.replace("return 0 }\n","return 0 }\n        log(\"settled \\n\") all_told(s)\n",1))
t+='''
fn all_told(s) {
    w = s[0]
    h = s[7]
    for i in 0 .. get8(w, LINKS) {
        r = link_record(s, i)
        log("  link ") log(decimal(i)) log(" at ") log(decimal(get4(s[1], get8(w, ALLLINKS) + (get8(w, LINK) + i) * 8))) log(":")
        for j in 0 .. 64 { one_told(s, r + 64 + j * ENTRY, j) }
        log("\\n")
        for j in 0 .. get8(h, r + 24) {
            z = (get8(w, LINK) + i) * FL + j * GUESS
            paste(w, S0, s[8][z : z + 128])
            log("      ") if get8(s[8], z + 128) { log("+ ") } else { log("- ") } log_s(w, S0) log("\\n")
        }
    }
}
fn one_told(s, e, j) {
    h = s[7]
    w = s[0]
    if get8(h, e) == 1 { log("  r") log(decimal(j)) log(" = ") paste(w, S0, h[e + SUM : e + SUM + 128]) log_s(w, S0) }
    if get8(h, e) == 2 { log("  r") log(decimal(j)) log(" = ") paste(w, S0, h[e + SUM : e + SUM + 128]) log_s(w, S0) log(" + ") log(decimal(get8(h, e + STRIDE))) log("*x") log(decimal(get8(h, e + NAME))) log(" l") log(decimal(get8(h, e + LEVEL))) }
}
'''
open(W+'/look.txt','w').write(t)
