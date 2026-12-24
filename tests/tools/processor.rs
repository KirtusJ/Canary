//! The processor as judge of the reader: linux.rs, which needs x86-64 Linux. Elsewhere this is a program that says so,
//! so that a plain `cargo test` builds on every system.
#[cfg(all(target_os = "linux", target_arch = "x86_64"))]
#[path = "linux.rs"]
mod linux;
fn main() {
    #[cfg(all(target_os = "linux", target_arch = "x86_64"))]
    linux::main();
    #[cfg(not(all(target_os = "linux", target_arch = "x86_64")))]
    { eprintln!("processor: only on x86-64 Linux"); std::process::exit(2) }
}
