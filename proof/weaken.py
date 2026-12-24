#!/usr/bin/env python3
"""Does the proof need every rule? Takes one rule out of the small checker at a time. Lean has to refuse the proof each time.
usage: weaken.py    needs lean on the path"""
import os, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); text = open(here + '/Canary.lean').read(); d = tempfile.mkdtemp()
LIST = [
 ('if k < 0 then none else match fs[i]? with', 'match fs[i]? with', 'facts may be taken a negative number of times'),
 ('s.t.isEmpty && decide (-r.times < s.c)', 'decide (-r.times < s.c)', 'names may be left over'),
 ('decide (-r.times < s.c)', 'decide (-r.times ≤ s.c)', 'the rest may be one too small'),
 ('decide (1 ≤ r.times) && match', 'match', 'a goal may be shown zero times'),
 ('f.below n && holds fs f r && follows', 'f.below n && follows', 'conclusions on the way are believed'),
 ('t.below s.names && shows h s offset && shows', 't.below s.names && shows', 'an address may be below its memory'),
 ('shows h s offset && shows h s ((p.bytes.plus offset (-1)).shift (-size))', 'shows h s offset', 'an address may be above its memory'),
 ('((p.bytes.plus offset (-1)).shift (-size))', '((p.bytes.plus offset (-1)).shift (-1))', 'only the first byte has to be inside'),
 ('(!write || p.write) && t.below', 't.below', 'what may be read may be written'),
 ('if t.below s.names && shows h s y && shows', 'if t.below s.names && shows', 'a number may be below zero'),
 ('l.facts.all fun f => shows h s (f.seen (seenAs shared names))', 'true', 'facts at a landing are believed'),
 ('| .below => [d.shift (-1)]', '| .below => [d.shift (-2)]', 'a comparison tells one too much'),
 ('facts := s.facts ++ learn h s c.not }', 'facts := s.facts ++ learn h s c }', 'after a jump that was not taken its condition is believed'),
 ('(lands.all fun l => way h parts shared lands code code.length (landed shared start l) l.place) &&', '', 'the ways from landings are not looked at'),
 ('| .store e size => let x := lin s e; if reaches h parts x.1 x.2 size true then some (some x.1) else none', '| .store e _ => let x := lin s e; some (some x.1)', 'writing is not looked at'),
 ('| b :: q, a :: r => b < a ∨ b ≤ a ∧ Falls q r', '| b :: q, a :: r => b ≤ a ∨ b ≤ a ∧ Falls q r', 'a number that stays the same counts as falling'),
]
def lean(t):
    open(d + '/T.lean', 'w').write(t)
    r = subprocess.run(['lean', d + '/T.lean'], capture_output=True, text=True, timeout=600)
    return r.returncode == 0 and 'sorry' not in r.stdout
assert lean(text), 'the proof itself does not hold'
bad = 0
for old, new, what in LIST:
    assert text.count(old) >= 1, what
    holds = lean(text.replace(old, new, 1))
    bad += holds
    print('STILL HOLDS:' if holds else 'refused:', what, flush=True)
print(f'{len(LIST)} rules taken out, {bad} proofs still hold')
sys.exit(bad > 0)
