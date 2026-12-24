#!/usr/bin/env python3
"""Does tests/edges.py notice a mistake? Puts one mistake at a time into a copy of the part around the checker, builds it, and runs the test.
The rules of the checker have their own list in mutants.py. usage: edges_mutants.py [WORK FOLDER]     takes about half a minute for each. ONLY=TEXT: those with this text"""
import os, shutil, subprocess, sys
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
work = sys.argv[1] if len(sys.argv) > 1 else '/tmp/edges_mutants'
M, K, A, J, O, E, S = 'src/main.rs', 'src/contract.rs', 'src/adopt.rs', 'src/json.rs', 'src/object.rs', 'src/elf.rs', 'src/mcp.rs'
LIST = [
 (M, 'known == Element::Fraction || known == Element::Unknown && (unit == 4 || unit == 8) && broken(l)', 'false', 'fractions are taken as whole numbers'),
 (M, 'known == Element::Fraction || known == Element::Unknown && (unit == 4 || unit == 8) && broken(l)', '(unit == 4 || unit == 8) && broken(l)', 'whole numbers in a list of fractions are only seen beside a broken one'),
 (M, 'if v < low || v > high { return Err(format!("{v} is not between {low} and {high}")) }', '', 'numbers are cut to fit'),
 (M, 'if signed == Some(false) { 0 } else', 'if false { 0 } else', 'negative numbers where there is no sign'),
 (M, 'Json::Number(n) if n.abs() > EXACT', 'Json::Number(n) if n.abs() > 9.1e15', 'numbers that JSON may have rounded'),
 (M, 'if v.is_finite() && bytes == 4 && (v as f32).is_infinite()', 'if false', 'a number too large for f32 becomes infinite'),
 (M, 'if v.is_nan() { "\\"NaN\\"".into() } else if v.is_infinite()', 'if false { "".into() } else if false', 'NaN and infinity are written as no JSON'),
 (M, 'if bytes == 4 { format!("{:?}", v as f32) } else { format!("{v:?}") } }', '{ format!("{v}") } }', 'fractions are written at full length'),
 (M, 'v.unsigned_abs()', 'v.wrapping_abs()', 'the smallest number of 64 bits is written as a number'),
 (M, 'Element::Fraction => fraction_text(if unit', 'Element::Fraction if false => fraction_text(if unit', 'fractions in memory are shown as their bits'),
 (M, 'Element::Signed => { let k', 'Element::Signed if false => { let k', 'negative numbers in memory are shown without a sign'),
 (M, 'if n.contract != m.functions[i].contract', 'if false', 'the contract of another function is believed'),
 (M, 'if holds[j] == Element::Unknown && (e == 4 || e == 8 ||', 'if false && (e == 4 || e == 8 ||', 'nothing is said where the kind is not known'),
 (M, 'let mut list = library(&m)?;', 'let mut list = vec![];', 'the library does not bring its contracts'),
 (M, '.is_some_and(|i| m.functions[i].contract == n.contract)', '.is_some()', 'a function is taken for one of the library because of its name'),
 ('src/json.rs', '.filter(|n: &f64| n.is_finite())', '.filter(|_: &f64| true)', '1e400 becomes infinity'),
 ('src/json.rs', 'if number.parse().is_ok_and(f64::is_infinite)', 'if false', 'nobody says that a number is too large'),
 (M, '{ holds[i] = Element::Signed }', '{}', 'a sign that somebody wrote is overlooked'),
 (M, 'e < 4 && *mode != Mode::Read && holds.contains(&Element::Signed)', 'false', 'small numbers lose their sign and nothing is said'),
 (M, 'Some(p) if refused == 0 => format!', 'Some(p) if refused == 99 => format!', 'a file that was not written is not mentioned'),
 (M, 'if !none { write(&p, &file)? }', 'write(&p, &file)?', 'a refusal replaces the module that was there'),
 (M, 'if refused > 0 { return Err(No(1,', 'if refused > 0 { return Err(No(2,', 'a refusal has the status of a missing file'),
 (M, 'if refused > 0 { return Err(No(1,', 'if refused > 99 { return Err(No(1,', 'a refusal looks like a success'),
 (M, 'rest.get(n).map_or(Ok(())', 'rest.get(99).map_or(Ok(())', 'arguments too many are passed over'),
 (M, 'if let Some((_, why)) = t.split_once("failed printing to stdout: ")', 'if let Some((_, why)) = t.split_once("never")', 'a full disk is a panic'),
 (M, 'hex(&sha256(t.as_bytes())[..4]).to_uppercase()', '"X"', 'two headers of the same name shut each other out'),
 (K, 'words(j, &WORDS).map_err(&say)?;', '', 'words nobody knows are passed over'),
 (K, 'for k in ["ends", "given", "optional"] { if', 'for k in ["ends", "given", "optional"] { if false &&', '"ends": "true" is passed over'),
 (K, 'for k in ["about", "out", "pieces"] { if', 'for k in ["about", "out", "pieces"] { if false &&', '"out": 64 is passed over'),
 (K, 'if !plain(n) { return', 'if false { return', 'inputs may be called anything'),
 (K, 'if name.len() > 64 || !name.is_ascii() || !plain(&name) { return', 'if false { return', 'functions may be called anything'),
 (K, "if b.contains(['<', '>', '=']) { return", 'if false { return', 'two comparisons in one'),
 (A, 'contract::words(&j, &["functions", "about"])?;', '', 'words beside "functions" are passed over'),
 (A, 'contract::words(h, &["at", "fact"])', 'Ok::<(), String>(())', 'words nobody knows in facts'),
 (A, 'Some(g) if g.is_number() && g.c < -(1 << 62) =>', 'Some(g) if false && g.is_number() =>', 'the message for a number below 0 does not help'),
 (A, 'if empty(&n.contract) { return', 'if false { return', 'a contract nobody can keep'),
 (A, 'lp::reason(&f, &Sum::number(-1)).is_some()', 'c.needs.len() > 1 || lp::reason(&f, &Sum::number(-1)).is_some()', 'narrow contracts are taken for empty ones'),
 (A, 'let more = if idle.is_empty()', 'let more = if true', 'a fact that was not used is not mentioned'),
 (K, 'if !contract.gives.is_empty() && contract.output.is_none()', 'if false', 'gives without out'),
 (O, ' || x == n.name)', ')', 'an input called like its function'),
 (O, 'if among(USED, &n.name) || ', 'if ', 'a function called main or size_t'),
 (O, 'if n.pieces.is_some() && list.iter().any(', 'if false && list.iter().any(', 'a function with the name of a part'),
 (S, 'crate::library(&s.module)?', 'vec![]', 'the tool server does not know the library'),
 (J, "s[..at].matches('\\n').count() + 1", '1', 'the line of a mistake in JSON is always the first'),
 (O, "while among(TAKEN, &x) || x.ends_with(\"_t\")", 'while x.ends_with("_t")', 'words of C and C++ as names in a header'),
 (O, "while among(TAKEN, &x) || x.ends_with(\"_t\")", 'while among(TAKEN, &x)', 'names of types as names in a header'),
 (O, '(x == "to" || x == "from" || x == n.name)', '(x == n.name)', 'an input called to beside the to of a part'),
 (O, 't.replace("*/", "* /")', 't.to_string()', 'a comment that ends too early'),
 (S, 'crate::said(&self.about, &self.module, n)?).map_err(|e| e.1)?', 'None).map_err(|e| e.1)?', 'the tool server does not use what it knows about types'),
 (S, '(None, Some(_)) => {', '(None, Some(_)) if false => {', 'the tool server takes no bare machine code'),
]
shutil.rmtree(work, ignore_errors=True)
shutil.copytree(here, work, ignore=shutil.ignore_patterns('target', '.git'))
env = dict(os.environ, CARGO_TARGET_DIR=work + '/target', CARGO_PROFILE_RELEASE_OPT_LEVEL='1', CARGO_PROFILE_RELEASE_DEBUG='0', RUSTFLAGS='-Awarnings')
def judge():
    b = subprocess.run(['cargo', 'build', '--release', '-q'], cwd=work, env=env, capture_output=True, text=True)
    if b.returncode: return 'does not build: ' + b.stderr[:300]
    t = subprocess.run([sys.executable, 'tests/edges.py', work + '/target/release/canary'], cwd=work, env=env, capture_output=True, text=True)
    return 'nothing is wrong' if t.returncode == 0 else 'noticed by ' + str(t.stdout.count('WRONG:')) + ' checks' if 'WRONG:' in t.stdout else 'the test broke: ' + t.stderr[-300:]
print('unchanged:', judge(), flush=True); missed = tried = 0
for file, old, new, what in LIST:
    if os.environ.get('ONLY', '') not in what: continue
    tried += 1
    text = open(f'{here}/{file}').read()
    if old not in text: print(f'{file}: cannot be found any more: {what}'); missed += 1; continue
    open(f'{work}/{file}', 'w').write(text.replace(old, new, 1)); r = judge(); open(f'{work}/{file}', 'w').write(text)
    missed += not r.startswith('noticed'); print(f'{r}: {what}', flush=True)
print(f'{tried} mistakes, {missed} not noticed'); sys.exit(missed > 0)
