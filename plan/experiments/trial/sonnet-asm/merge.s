.intel_syntax noprefix
merge:
    xor r9, r9
    xor r10, r10
    xor r11, r11
both:
    cmp r9, rsi
    jae restb
    cmp r10, rcx
    jae resta
    mov eax, dword ptr [rdi+r9*4]
    mov r11d, dword ptr [rdx+r10*4]
    cmp r11d, eax
    jb takeb
    lea r11, [r9+r10]
    mov dword ptr [r8+r11*4], eax
    inc r9
    jmp both
takeb:
    lea rax, [r9+r10]
    mov dword ptr [r8+rax*4], r11d
    inc r10
    jmp both
resta:
    cmp r9, rsi
    jae done
    mov eax, dword ptr [rdi+r9*4]
    lea r11, [r9+r10]
    mov dword ptr [r8+r11*4], eax
    inc r9
    jmp resta
restb:
    cmp r10, rcx
    jae done
    mov eax, dword ptr [rdx+r10*4]
    lea r11, [r9+r10]
    mov dword ptr [r8+r11*4], eax
    inc r10
    jmp restb
done:
    ret
