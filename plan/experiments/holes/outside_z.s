.intel_syntax noprefix
.section .text.top,"ax",@progbits
.globl top
.type top,@function
top:                     # top(a: read u8[65], x: u64) -> u64
  mov rax, 0x7fffffffffff
  lzcnt rax, rsi
  movzx eax, byte ptr [rdi+rax]
  ret
.size top,.-top
