.intel_syntax noprefix
merge:
  xor r9d, r9d
  xor r10d, r10d
  xor r11d, r11d
loop_m:
  lea rax, [rsi+rcx]
  cmp r11, rax
  jae done_m
  cmp r9, rsi
  jae only_b
  cmp r10, rcx
  jae only_a
  mov eax, [rdi+r9*4]
  cmp eax, [rdx+r10*4]
  ja take_b
  mov [r8+r11*4], eax
  inc r9
  inc r11
  jmp loop_m
take_b:
  mov eax, [rdx+r10*4]
  mov [r8+r11*4], eax
  inc r10
  inc r11
  jmp loop_m
only_b:
  cmp r10, rcx
  jae done_m
  mov eax, [rdx+r10*4]
  mov [r8+r11*4], eax
  inc r10
  inc r11
  jmp loop_m
only_a:
  mov eax, [rdi+r9*4]
  mov [r8+r11*4], eax
  inc r9
  inc r11
  jmp loop_m
done_m:
  ret
