.intel_syntax noprefix
.section .text.pickw,"ax",@progbits
.globl pickw
.type pickw,@function
pickw:                   # pickw(a: read u8[n], n, i) needs i < n ; keeps i on its stack while it calls tick(7)
  push rbx
  sub rsp, 32
  mov rbx, rdi
  mov qword ptr [rsp], rdx
  mov edi, 7
  call tick
  mov rdx, qword ptr [rsp]
  movzx eax, byte ptr [rbx+rdx]
  add rsp, 32
  pop rbx
  ret
.size pickw,.-pickw
