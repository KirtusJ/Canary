//! Canary: machine code with a contract, checked and not trusted.
//!
//! Three files are trusted: [`check`] with the rules, [`module`] with the format, and the reader of instructions
//! for the processor in use, [`x86`] or [`arm`]. They allocate, and need nothing else.
#![no_std]
#![forbid(unsafe_code)]
extern crate alloc;
pub mod arm;
pub mod check;
pub mod module;
pub mod sum;
pub mod x86;
