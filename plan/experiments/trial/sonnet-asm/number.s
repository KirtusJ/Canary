.intel_syntax noprefix
number:
    mov r8, rdx
    xor rcx, rcx
    xor r9, r9
    mov r10, 10
loop:
    cmp rcx, rsi
    jae end
    movzx r11d, byte ptr [rdi+rcx]
    sub r11d, 48
    cmp r11d, 9
    ja end
    mov rax, r9
    mul r10
    jc fail
    add rax, r11
    jc fail
    mov r9, rax
    inc rcx
    jmp loop
end:
    mov qword ptr [r8], r9
    mov rax, rcx
    ret
fail:
    xor eax, eax
    ret
