.intel_syntax noprefix
largest:
  movsxd rax, dword ptr [rdi]
  mov rdx, 1
  cmp rdx, rsi
  jae done_l
loop_l:
  movsxd rcx, dword ptr [rdi+rdx*4]
  cmp rcx, rax
  jle skip_l
  mov rax, rcx
skip_l:
  inc rdx
  cmp rdx, rsi
  jb loop_l
done_l:
  ret
