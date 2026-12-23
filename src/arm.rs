//! ARM64, still empty.
use crate::check::{Machine, Op};
use alloc::vec::Vec;
pub static MACHINE: Machine = Machine { stack: 31, kept: &[], inputs: &[], output: 0, pushed: 0, red: 0, entry: 0, step: 4, decode };
pub fn decode(_: &[u8], _: usize, _: &mut Vec<Op>) -> Option<usize> { None }
