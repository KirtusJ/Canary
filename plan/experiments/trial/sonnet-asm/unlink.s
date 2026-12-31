.intel_syntax noprefix
unlink:
    mov edx, edx
    mov ecx, ecx
    mov rax, rdx
    xor r8, r8
loop:
    cmp r8, rsi
    jae fail
    mov r9d, dword ptr [rdi+rax*4]
    cmp r9, rcx
    je found
    mov rax, r9
    inc r8
    jmp loop
found:
    mov r10d, dword ptr [rdi+rcx*4]
    mov dword ptr [rdi+rax*4], r10d
    mov dword ptr [rdi+rcx*4], ecx
    mov eax, 1
    ret
fail:
    xor eax, eax
    ret
