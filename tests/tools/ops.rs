//! What the reader makes of bytes: one line of hexadecimal in, length and operations out. For comparison with other readers.
use std::io::{BufRead, Write};
fn main() {
    let machine = canary::module::machine(std::env::args().nth(1).map_or(1, |a| a.parse().unwrap())).unwrap();
    let mut out = std::io::BufWriter::new(std::io::stdout());
    for l in std::io::stdin().lock().lines() {
        let l = l.unwrap();
        let b: Vec<u8> = (0..l.len() / 2).map(|i| u8::from_str_radix(&l[2 * i..2 * i + 2], 16).unwrap()).collect();
        let mut ops = vec![];
        match (machine.decode)(&b, 0, &mut ops) { None => writeln!(out, "-").unwrap(), Some(n) => writeln!(out, "{n} {ops:?}").unwrap() }
    }
}
