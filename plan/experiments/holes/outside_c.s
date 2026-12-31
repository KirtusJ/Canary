.intel_syntax noprefix
.section .text.two,"ax",@progbits
.globl two
.type two,@function
two: mov dword ptr [rsi], ecx
  mov eax, dword ptr [rdi]
  mov eax, dword ptr [rdi+rax*4]
  ret
.size two,.-two
.section .text.same,"ax",@progbits
.globl same
.type same,@function
same: sub rsp,8
  mov rcx,-1
  mov rdx,rsi
  mov rsi,rdi
  call two
  add rsp,8
  ret
.size same,.-same
.section .text.long_,"ax",@progbits
.globl long_
.type long_,@function
long_: xor eax,eax
.rept 130
  mov ecx, dword ptr [rdi]
  xor eax, ecx
.endr
  ret
.size long_,.-long_
