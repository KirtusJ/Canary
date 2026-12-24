.intel_syntax noprefix
crc32:
  mov eax, 0xffffffff
  xor r8d, r8d
byte_loop_c:
  cmp r8, rsi
  jae finish_c
  movzx ecx, byte ptr [rdi+r8]
  xor eax, ecx
  xor r9d, r9d
bit_loop_c:
  shr eax, 1
  jnc no_xor_c
  xor eax, 0xedb88320
no_xor_c:
  inc r9d
  cmp r9d, 8
  jb bit_loop_c
  inc r8
  jmp byte_loop_c
finish_c:
  not eax
  ret
