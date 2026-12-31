.intel_syntax noprefix
number:
  mov r11, rdx
  xor r8d, r8d
  xor r9d, r9d
loop_n:
  cmp r8, rsi
  jae end_n
  movzx ecx, byte ptr [rdi+r8]
  sub ecx, 48
  cmp ecx, 9
  ja end_n
  mov rax, r9
  mov r10d, 10
  mul r10
  test rdx, rdx
  jnz overflow_n
  add rax, rcx
  jc overflow_n
  mov r9, rax
  inc r8
  jmp loop_n
end_n:
  mov [r11], r9
  mov rax, r8
  ret
overflow_n:
  xor eax, eax
  ret
