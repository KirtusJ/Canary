.intel_syntax noprefix
sum8:
  pxor xmm0, xmm0
  pxor xmm2, xmm2
  xor r8d, r8d
blocks_s:
  lea rax, [r8+16]
  cmp rax, rsi
  ja tail_s
  movdqu xmm1, [rdi+r8]
  psadbw xmm1, xmm2
  paddq xmm0, xmm1
  mov r8, rax
  jmp blocks_s
tail_s:
  pshufd xmm1, xmm0, 0xEE
  paddq xmm0, xmm1
  movq rdx, xmm0
tail_loop_s:
  cmp r8, rsi
  jae done_s
  movzx eax, byte ptr [rdi+r8]
  add rdx, rax
  inc r8
  jmp tail_loop_s
done_s:
  mov rax, rdx
  ret
