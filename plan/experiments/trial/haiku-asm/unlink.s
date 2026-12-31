.intel_syntax noprefix
unlink:
  mov ecx, ecx
  mov r8d, edx
  xor r9d, r9d
loop_u:
  cmp r9, rsi
  jae notfound_u
  mov r10d, [rdi+r8*4]
  cmp r10d, ecx
  je found_u
  mov r8d, r10d
  inc r9
  jmp loop_u
found_u:
  mov r10d, [rdi+rcx*4]
  mov [rdi+r8*4], r10d
  mov [rdi+rcx*4], ecx
  mov eax, 1
  ret
notfound_u:
  xor eax, eax
  ret
