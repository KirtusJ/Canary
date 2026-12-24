.intel_syntax noprefix
largest:
    movsxd rax, dword ptr [rdi]
    mov rcx, 1
loop:
    cmp rcx, rsi
    jae done
    movsxd rdx, dword ptr [rdi+rcx*4]
    cmp rdx, rax
    cmovg rax, rdx
    inc rcx
    jmp loop
done:
    ret
