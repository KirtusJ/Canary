.intel_syntax noprefix
reverse:
    xor rax, rax
    mov rcx, rsi
loop:
    cmp rax, rcx
    jae done
    dec rcx
    cmp rax, rcx
    jae done
    mov r8d, dword ptr [rdi+rax*4]
    mov r9d, dword ptr [rdi+rcx*4]
    mov dword ptr [rdi+rax*4], r9d
    mov dword ptr [rdi+rcx*4], r8d
    inc rax
    jmp loop
done:
    ret
