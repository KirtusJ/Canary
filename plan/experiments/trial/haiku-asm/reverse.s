.intel_syntax noprefix
reverse:
  cmp rsi, 2
  jb done_r
  xor eax, eax
  lea rdx, [rsi-1]
loop_r:
  mov ecx, [rdi+rax*4]
  mov r8d, [rdi+rdx*4]
  mov [rdi+rax*4], r8d
  mov [rdi+rdx*4], ecx
  inc rax
  dec rdx
  cmp rax, rdx
  jb loop_r
done_r:
  xor eax, eax
  ret
